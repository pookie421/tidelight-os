# Translation

You can help by reviewing text, reporting a language issue, or preparing
Tidelight’s own interface to be translated. The 1.1 Welcome app embeds
English strings in Python. Upstream Ubuntu and Xfce packages supply their own
translations.

## Report language feedback

Include the language and region, the exact screen and English text if known,
and the wording you suggest. Explain unfamiliar terminology or why the
translation changes the meaning. A cropped screenshot helps when it shows the
full label or the surrounding controls.
[Documentation or translation issue](https://github.com/pookie421/tidelight-os/issues/new?template=04-docs-and-translation.yml)

For a localized documentation page, propose the language and guide together.
Link back to the source guide and record which revision you translated so
later changes can be tracked.

## Prepare the interface for translation

- Inventory visible text in [Welcome](../../overlay/usr/local/bin/tidelight-welcome),
  [application entries](../../overlay/usr/share/applications), and the
  [desktop launchers](../../overlay/etc/skel/.config/xfce4/panel).
- Identify text that needs context or has placeholders or plurals. Keep each
  complete message available to the translator and document what variables
  represent.
- Propose an extraction, catalog, and fallback workflow before distributing
  translated builds. Add instructions to update catalogs and preview a locale.
- Check layout with longer labels and right-to-left text as the localization
  mechanism develops. Review menu access and keyboard navigation with a
  speaker of the language when possible.

Start with a small set of labels and include the exact component to help
maintainers route a change. [Code guide](code.md)
