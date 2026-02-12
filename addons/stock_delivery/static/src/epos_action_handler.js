import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

async function ePosPrint(ip, report) {
    const params = {
        method: "POST",
        body: report,
        signal: AbortSignal.timeout(15000),
    };

    try {
        const res = await fetch(`http://${ip}/cgi-bin/epos/service.cgi?devid=local_printer`, params);
        const body = await res.text();
        const parser = new DOMParser();
        const parsedBody = parser.parseFromString(body, "application/xml");
        const response = parsedBody.querySelector("response");
        return {
            result: response.getAttribute("success") === "true",
            errorCode: response.getAttribute("code"),
        };
    } catch {
        return {
            result: false,
        };
    }
}

async function ePosActionHandler(action, options, env) {
    const orm = env.services.orm;
    if (!action.epos_printer_ip) {
        return false;
    }
    const reports = await orm.call("ir.actions.report", "render_epos", [
        action.context.active_ids,
    ]);

    // print jobs one by one and retry if the printers is waiting for the user to eject the paper
    while (reports.length > 0) {
        const res = await ePosPrint(action.epos_printer_ip, reports.at(-1));

        if (res.result) {
            reports.pop();
            continue;
        }

        if (res.errorCode === "ERROR_WAIT_EJECT") {
            await new Promise(r => setTimeout(r, 1000));
            continue;
        }

        env.services.notification.add(_t(
            "Error occurred while printing the document. Please check the printer and try again: %s",
                res.errorCode
            ), {
                type: "danger",
            },
        );
    }
    options.onClose?.();
    return true;
}

registry
    .category("ir.actions.report handlers")
    .add("epos_action_andler", ePosActionHandler);
