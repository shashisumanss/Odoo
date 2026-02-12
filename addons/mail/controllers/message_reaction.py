# Part of Odoo. See LICENSE file for full copyright and licensing details.

from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request
from odoo.addons.mail.controllers.thread import ThreadController
from odoo.addons.mail.tools.discuss import add_guest_to_context, Store


class MessageReactionController(ThreadController):
    @http.route("/mail/message/reaction", methods=["POST"], type="jsonrpc", auth="public")
    @add_guest_to_context
    def mail_message_reaction(self, message_id, content, action, **kwargs):
        message_su = request.env["mail.message"].sudo().browse(int(message_id)).exists()
        if not message_su:
            raise NotFound()
        thread_model = request.env[message_su.model]
        reaction_access_mode = (
            thread_model._mail_message_reaction_access
            if hasattr(thread_model, "_mail_message_reaction_access")
            else "create"
        )
        message = self._get_message_with_access(
            int(message_id), mode=reaction_access_mode, **kwargs
        )
        if not message:
            raise NotFound()
        partner, guest = self._get_reaction_author(message, **kwargs)
        if not partner and not guest:
            raise NotFound()
        store = Store()
        # sudo: mail.message - access mail.message.reaction through an accessible message is allowed
        message.sudo()._message_reaction(content, action, partner, guest, store)
        return store.get_result()

    def _get_reaction_author(self, message, **kwargs):
        user, guest = request.env["res.users"]._get_current_persona()
        return (user.partner_id, guest)
