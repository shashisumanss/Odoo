import { Component } from "@odoo/owl";
import { standardFieldProps } from "../standard_field_props";
import { SelectMenu } from "@web/core/select_menu/select_menu";
import { hasTouch } from "@web/core/browser/feature_detection";

export class BaseBadgeField extends Component {
    static template = "web.BaseBadgeField";
    static props = {
        ...standardFieldProps,
        badgeLimit: { type: Number, optional: true },
        placeholder: { type: String, optional: true },
        spanClasses: { type: [Object, String], optional: true },
        getBadgeClassNames: { type: Function, optional: true },
        options: { type: Array },
        string: { type: String },
        value: [String, Number, Boolean],
        onChange: { type: Function },
    };

    static components = {
        SelectMenu,
    };

    get options() {
        return this.props.options;
    }

    get string() {
        return this.props.string;
    }

    get value() {
        return this.props.value;
    }

    get hasMoreThanMax() {
        return this.props.badgeLimit && this.options.length > this.props.badgeLimit;
    }

    get selectOptions() {
        return this.options.map(([value, label]) => ({ value, label }));
    }

    get isBottomSheet() {
        return this.env.isSmall && hasTouch();
    }

    stringify(value) {
        return JSON.stringify(value);
    }

    onChange(value) {
        this.props.onChange(value);
    }

    getBadgeClassNames(option = false) {
        if (this.props.getBadgeClassNames) {
            return this.props.getBadgeClassNames(option);
        }
        return this.props.readonly ? "" : { active: this.value === option[0] };
    }
}

export const extractStandardFieldProps = (props = {}) => ({
    id: props.id,
    name: props.name,
    readonly: props.readonly,
    record: props.record,
});
