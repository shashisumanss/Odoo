import { BuilderAction } from "@html_builder/core/builder_action";
import { Plugin } from "@html_editor/plugin";
import { BaseOptionComponent } from "@html_builder/core/utils";
import { registry } from "@web/core/registry";
import { withSequence } from "@html_editor/utils/resource";
import { BEGIN } from "@html_builder/utils/option_sequence";
import { _t } from "@web/core/l10n/translation";
import { renderToElement } from "@web/core/utils/render";

export class AutofillRecordPlugin extends Plugin {
    static id = "autofillRecordOption";
    static shared = ["createFragment"];

    resources = {
        builder_options: [withSequence(BEGIN, AutofillRecordOption)],
        builder_actions: {
            SelectRecordAction,
        },
    };

    /**
     * Create a filled snippet fragment matching the passed model and ID.
     * Available fragments are determined by the contents fo the mass_mailing.autofill-snippets registry.
     */
    async createFragment(model, id, fragmentKey) {
        const autofillSnippet = registry.category("mass_mailing.autofill-snippets").get(model);
        const recordData = await this.services.orm.read(model, [id], autofillSnippet.fields);
        const additionalContext = await autofillSnippet.additionalRenderingContext(
            recordData[0],
            this.services
        );
        const fragmentTemplate = autofillSnippet.getSnippetName(fragmentKey);
        const newEl = this.document.createElement("div");
        newEl.appendChild(
            renderToElement(fragmentTemplate, {
                record: recordData[0],
                ...additionalContext,
            })
        );
        newEl.dataset.model = model;
        newEl.dataset.id = id;
        return newEl;
    }
}

export class AutofillRecordOption extends BaseOptionComponent {
    static template = "mass_mailing.autofillRecordOption";
    static selector = ".s_autofill_record";

    getElementDataModel() {
        return this.env.getEditingElement().dataset.model;
    }

    getModelDisplayName() {
        return this.env.getEditingElement().dataset.modelDisplayName || _t("Record");
    }

    getElementFragmentKey() {
        return this.env.getEditingElement().dataset.fragmentKey;
    }
}

class SelectRecordAction extends BuilderAction {
    static dependencies = ["autofillRecordOption"];
    static id = "selectRecordAction";
    setup() {
        this.utils = this.dependencies.autofillRecordOption;
    }

    getValue({ editingElement: el }) {
        if (el.dataset.id) {
            return JSON.stringify({
                id: parseInt(el.dataset.id),
                display_name: el.dataset.displayName,
                name: el.dataset.name,
            });
        }
        return;
    }

    async apply({ editingElement: el, value, params }) {
        value = JSON.parse(value);
        const newEl = await this.utils.createFragment(params.model, value.id, params.fragmentKey);
        newEl.dataset.name = value.name;
        newEl.dataset.displayName = value.display_name;

        // Carry over class list, style and template name from old element
        newEl.classList.add(...el.classList);
        newEl.dataset.fragmentKey = params.fragmentKey;
        newEl.style.cssText = el.style.cssText;

        // Replace element all-at-once to avoid triggering too many DOM mutations
        el.replaceWith(newEl);
    }
}

registry.category("mass_mailing-plugins").add(AutofillRecordPlugin.id, AutofillRecordPlugin);
