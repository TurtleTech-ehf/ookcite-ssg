(function (wp) {
  const el = wp.element.createElement;
  const registerBlockType = wp.blocks.registerBlockType;
  const InspectorControls = wp.blockEditor.InspectorControls;
  const useBlockProps = wp.blockEditor.useBlockProps;
  const PanelBody = wp.components.PanelBody;
  const TextControl = wp.components.TextControl;
  const SelectControl = wp.components.SelectControl;
  const ToggleControl = wp.components.ToggleControl;
  const ServerSideRender = wp.serverSideRender;

  registerBlockType("ookcite/collection", {
    edit: function (props) {
      const attrs = props.attributes;
      const setAttributes = props.setAttributes;
      const blockProps = useBlockProps();

      return el(
        "div",
        blockProps,
        el(
          InspectorControls,
          null,
          el(
            PanelBody,
            { title: "OokCite Collection Settings", initialOpen: true },
            el(TextControl, {
              label: "Share Token or Alias",
              help: "The token from /shared/TOKEN or an alias configured under Settings -> OokCite.",
              value: attrs.token,
              onChange: function (v) { setAttributes({ token: v }); }
            }),
            el(TextControl, {
              label: "Heading Override",
              value: attrs.title,
              onChange: function (v) { setAttributes({ title: v }); }
            }),
            el(SelectControl, {
              label: "Group By",
              value: attrs.group,
              options: [
                { label: "Year", value: "year" },
                { label: "None", value: "none" }
              ],
              onChange: function (v) { setAttributes({ group: v }); }
            }),
            el(SelectControl, {
              label: "Theme",
              value: attrs.theme,
              options: [
                { label: "Auto", value: "auto" },
                { label: "Light", value: "light" },
                { label: "Dark", value: "dark" }
              ],
              onChange: function (v) { setAttributes({ theme: v }); }
            }),
            el(ToggleControl, {
              label: "Show Faceted Filters & Export",
              checked: attrs.facets !== "false",
              onChange: function (v) { setAttributes({ facets: v ? "true" : "false" }); }
            }),
            el(ToggleControl, {
              label: "Open-Access PDFs Only",
              checked: attrs.oa_only === "true",
              onChange: function (v) { setAttributes({ oa_only: v ? "true" : "false" }); }
            }),
            el(TextControl, {
              label: "Filter by Year",
              value: attrs.year,
              onChange: function (v) { setAttributes({ year: v }); }
            }),
            el(TextControl, {
              label: "Filter by Tag",
              value: attrs.tag,
              onChange: function (v) { setAttributes({ tag: v }); }
            })
          )
        ),
        attrs.token
          ? el(ServerSideRender, {
              block: "ookcite/collection",
              attributes: attrs
            })
          : el(
              "div",
              {
                style: {
                  padding: "16px",
                  border: "1px dashed #888",
                  borderRadius: "6px"
                }
              },
              "Enter an OokCite Share Token or Alias in the block inspector."
            )
      );
    },
    save: function () {
      return null;
    }
  });
})(window.wp);
