from __future__ import annotations

import functools
import logging
import threading
import typing
import psycopg2
from psycopg2.errors import ReadOnlySqlTransaction
from werkzeug.exceptions import HTTPException, NotFound
from werkzeug.security import safe_join

from odoo.api import Environment
from odoo.exceptions import AccessDenied
from odoo.modules.registry import Registry
from odoo.tools import config

if typing.TYPE_CHECKING:
    import werkzeug.routing

    from .requestlib import Request
    from .routing_map import Endpoint

_logger = logging.getLogger('odoo.http')

NOT_FOUND_NODB = """\
<!DOCTYPE html>
<title>404 Not Found</title>
<h1>Not Found</h1>
<p>No database is selected and the requested URL was not found in the server-wide controllers.</p>
<p>Please verify the hostname, <a href=/web/login>login</a> and try again.</p>

<!-- Alternatively, use the X-Odoo-Database header. -->
"""


def serve_static(request: Request) -> Response:
    """ Serve a static file from the file system. """
    module, _, path = request.httprequest.path[1:].partition('/static/')
    try:
        directory = root.static_path(module)
        if not directory:
            raise NotFound(f'Module "{module}" not found.\n')
        filepath = safe_join(directory, path)
        debug = (
            'assets' in request.session.debug and
            ' wkhtmltopdf ' not in request.httprequest.user_agent.string
        )
        res = Stream.from_path(filepath, public=True).get_response(
            max_age=0 if debug else STATIC_CACHE,
            content_security_policy=None,
        )
        root.set_csp(res)
        return res
    except OSError:  # cover both missing file and invalid permissions
        raise NotFound(f'File "{path}" not found in module {module}.\n')


def serve_nodb(request: Request) -> Response:
    """
    Dispatch the request to its matching controller in a
    database-free environment.
    """
    try:
        router = root.nodb_routing_map.bind_to_environ(request.httprequest.environ)
        try:
            rule, args = router.match(return_rule=True)
        except NotFound as exc:
            exc.response = Response(NOT_FOUND_NODB, status=exc.code, headers=[
                ('Content-Type', 'text/html; charset=utf-8'),
            ])
            raise
        request._set_request_dispatcher(rule)
        request.dispatcher.pre_dispatch(rule, args)
        endpoint: Endpoint = rule.endpoint  # type: ignore
        response = request.dispatcher.dispatch(endpoint, args)
        request.dispatcher.post_dispatch(response)
        return response
    except HTTPException as exc:
        if exc.code is not None:
            raise
        # Valid response returned via werkzeug.exceptions.abort
        response = exc.get_response()
        HttpDispatcher(request).post_dispatch(response)
        return response


def serve_db(request: Request) -> Response:
    """ Load the ORM and use it to process the request. """
    # reuse the same cursor for building, checking the registry, for
    # matching the controller endpoint and serving the data
    cr = None
    try:
        # get the registry and cursor (RO)
        try:
            registry = Registry(request.db)
            cr = registry.cursor(readonly=True)
            request.registry = registry.check_signaling(cr)
        except (AttributeError, psycopg2.OperationalError, psycopg2.ProgrammingError) as e:
            raise RegistryError(f"Cannot get registry {request.db}") from e

        # find the controller endpoint to use
        request.env = Environment(cr, request.session.uid, request.session.context)
        try:
            rule, args = request.registry['ir.http']._match(request.httprequest.path)
        except NotFound as not_found_exc:
            # no controller endpoint matched -> fallback or 404
            serve_func = functools.partial(_serve_ir_http_fallback, request, not_found_exc)
            readonly = True
        else:
            # a controller endpoint matched -> dispatch it the request
            request._set_request_dispatcher(rule)
            serve_func = functools.partial(serve_ir_http, request, rule, args)
            endpoint: Endpoint = rule.endpoint  # type: ignore
            readonly = endpoint.routing['readonly']
            if callable(readonly):
                readonly = readonly(endpoint.func.__self__, rule, args)

        # keep on using the RO cursor when a readonly route matched,
        # and for serve fallback
        if readonly and cr.readonly:
            threading.current_thread().cursor_mode = 'ro'
            try:
                return retrying(serve_func, env=request.env)
            except ReadOnlySqlTransaction as exc:
                # although the controller is marked read-only, it
                # attempted a write operation, try again using a
                # read/write cursor
                _logger.warning("%s, retrying with a read/write cursor", exc.args[0].rstrip(), exc_info=True)
                threading.current_thread().cursor_mode = 'ro->rw'
            except Exception as exc:  # noqa: BLE001
                raise _update_served_exception(request, exc)
        else:
            threading.current_thread().cursor_mode = 'rw'

        # we must use a RW cursor when a read/write route matched, or
        # there was a ReadOnlySqlTransaction error
        if cr.readonly:
            cr.close()
            cr = request.env.registry.cursor()
        else:
            # the cursor is already a RW cursor, start a new transaction
            # that will avoid repeatable read serialization errors because
            # check signaling is not done in `retrying` and that function
            # would just succeed the second time
            cr.rollback()
        assert not cr.readonly
        request.env = request.env(cr=cr)
        try:
            return retrying(serve_func, env=request.env)
        except Exception as exc:  # noqa: BLE001
            raise _update_served_exception(request, exc)
    except HTTPException as exc:
        if exc.code is not None:
            raise
        # Valid response returned via werkzeug.exceptions.abort
        response = exc.get_response()
        HttpDispatcher(request).post_dispatch(response)
        return response
    finally:
        request.env = None
        if cr is not None:
            cr.close()


def _update_served_exception(request: Request, exc: Exception) -> Exception:
    if isinstance(exc, HTTPException) and exc.code is None:
        return exc  # bubble up to _serve_db
    if (
        'werkzeug' in config['dev_mode']
        and request.dispatcher.routing_type != JsonRPCDispatcher.routing_type
    ):
        return exc  # bubble up to werkzeug.debug.DebuggedApplication
    if not hasattr(exc, 'error_response'):
        if isinstance(exc, AccessDenied):
            exc.suppress_traceback()
        exc.error_response = request.registry['ir.http']._handle_error(exc)
    return exc


def _serve_ir_http_fallback(request: Request, not_found: NotFound) -> Response:
    """
    Called when no controller match the request path. Delegate to
    ``ir.http._serve_fallback`` to give modules the opportunity to
    find an alternative way to serve the request. In case no module
    provided a response, a generic 404 - Not Found page is returned.
    """
    request.params = request.get_http_params()
    request.registry['ir.http']._auth_method_public()
    response = request.registry['ir.http']._serve_fallback()
    if response:
        request.registry['ir.http']._post_dispatch(response)
        return response

    no_fallback = NotFound()
    no_fallback.__context__ = not_found  # During handling of {not_found}, {no_fallback} occurred:
    no_fallback.error_response = request.registry['ir.http']._handle_error(no_fallback)
    raise no_fallback


def serve_ir_http(request: Request, rule: werkzeug.routing.Rule, args) -> Response:
    """
    Called when a controller match the request path. Delegate to
    ``ir.http`` to serve a response.
    """
    request.registry['ir.http']._authenticate(rule.endpoint)
    request.registry['ir.http']._pre_dispatch(rule, args)
    response = request.dispatcher.dispatch(rule.endpoint, args)
    request.registry['ir.http']._post_dispatch(response)
    return response


# ruff: noqa: E402
from .dispatcher import HttpDispatcher, JsonRPCDispatcher
from .response import Response
from .retrying import retrying
from .router import RegistryError, root
from .stream import STATIC_CACHE, Stream
