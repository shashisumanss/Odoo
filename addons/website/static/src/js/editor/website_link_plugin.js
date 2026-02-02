import { patch } from "@web/core/utils/patch";
import { LinkPlugin } from "@html_editor/main/link/link_plugin";

patch(LinkPlugin.prototype, {
    applyLinkChanges(params, cursorsToRestore) {
        cursorsToRestore = super.applyLinkChanges(params, cursorsToRestore);
        if (params.relValue) {
            this.linkInDocument.setAttribute("rel", params.relValue);
        } else {
            this.linkInDocument.removeAttribute("rel");
        }
        if (params.linkTarget) {
            this.linkInDocument.setAttribute("target", params.linkTarget);
        } else {
            this.linkInDocument.removeAttribute("target");
        }
        return cursorsToRestore;
    },
});
