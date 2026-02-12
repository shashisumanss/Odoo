import { BaseBadgeField, extractStandardFieldProps } from "./base_badge_field";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { standardFieldProps } from "../standard_field_props";
import { Component, xml } from "@odoo/owl";

export class BadgesSelectionField extends Component {
    static template = xml`
        <BaseBadgeField t-props="baseBadgeProps" />
    `;
    static props = {
        ...standardFieldProps,
        iconMapping: { type: Object, optional: true },
        allowedSelectionField: { type: String, optional: true },
        badgeLimit: { type: Number, optional: true },
        placeholder: { type: String, optional: true },
        defaultIcon: { type: String, optional: true },
    };
    static defaultProps = {
        iconMapping: {},
    };
    static components = {
        BaseBadgeField,
    };

    get options() {
        const { record, name, allowedSelectionField } = this.props;
        let options = record.fields[name].selection;

        if (allowedSelectionField) {
            const allowedOptions = record.data[allowedSelectionField];
            options = options.filter(([value]) => allowedOptions.includes(value));
        }

        // Map icons to options
        return options.map(([value, label]) => {
            const icon = this.props.iconMapping[value] ?? this.props.defaultIcon;
            return [value, label, icon];
        });
    }

    get string() {
        const recordData = this.props.record.data[this.props.name];
        if (recordData === false) {
            return "";
        }

        const selected = this.options.find((o) => o[0] === recordData);
        if (selected) {
            return selected[1];
        }

        return "";
    }

    get value() {
        return this.props.record.data[this.props.name];
    }

    onChange(value) {
        if (value === this.value) {
            const { required } = this.props.record.fields[this.props.name];
            if (!required) {
                this.props.record.update({ [this.props.name]: false });
            }
        } else {
            this.props.record.update({ [this.props.name]: value });
        }
    }

    get baseBadgeProps() {
        return {
            ...extractStandardFieldProps(this.props),
            onChange: this.onChange.bind(this),
            badgeLimit: this.props.badgeLimit,
            placeholder: this.props.placeholder,
            options: this.options,
            string: this.string,
            value: this.value,
        };
    }
}

export const badgesSelectionField = {
    component: BadgesSelectionField,
    displayName: _t("Badges"),
    supportedTypes: ["selection"],
    supportedOptions: [
        {
            label: _t("Maximum Visible Badges"),
            name: "badgeLimit",
            type: "number",
            default: 0,
            placeholder: _t("Unlimited"),
            help: _t("Displays a dropdown if the badge count is higher than this value."),
        },
    ],
    isEmpty: (record, fieldName) => record.data[fieldName] === false,
    extractProps: ({ options, placeholder }) => ({
        placeholder,
        defaultIcon: options.default_icon,
        badgeLimit: options.badgeLimit,
        iconMapping: options.icon_mapping,
        allowedSelectionField: options.allowed_selection_field,
    }),
};

registry.category("fields").add("badges_selection", badgesSelectionField);
