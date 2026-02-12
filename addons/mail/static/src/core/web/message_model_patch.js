import { fields } from "@mail/model/export";
import { Message } from "@mail/core/common/message_model";

import { patch } from "@web/core/utils/patch";

/** @type {import("models").Message} */
const messagePatch = {
    setup(){
        super.setup();
        this.is_bookmarked = fields.Attr(false, {
            onUpdate() {
                const bookmarkBox = this.store.bookmarkBox;
                if (this.is_bookmarked) {
                    bookmarkBox.messages.add(this);
                } else {
                    bookmarkBox.messages.delete(this);
                }
            },
        });
    },
    /** @param {import("models").Thread} thread the thread where the message is shown */
    canReplyAll(thread) {
        return this.canForward(thread) && !this.isNote;
    },
    /** @param {import("models").Thread} thread */
    canForward(thread) {
        if (!thread) {
            return false;
        }
        return (
            !["discuss.channel", "mail.box"].includes(thread.model) &&
            ["comment", "email"].includes(this.message_type)
        );
    },
};
patch(Message.prototype, messagePatch);
