import { Thread } from "@mail/core/common/thread_model";

import { patch } from "@web/core/utils/patch";

const threadPatch = {
    getFetchParams({ env } = {}) {
        return {
            ...super.getFetchParams(...arguments),
            ...(env?.inPortal ? { only_portal: true } : {}),
        };
    },
};
patch(Thread.prototype, threadPatch);
