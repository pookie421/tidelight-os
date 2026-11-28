# Accessibility

Everyone can contribute an accessibility result. One blocked step with clear
instructions is enough to start. Report a barrier you encounter in Welcome,
the launcher, a setting, the installer, or the documentation.
[Accessibility report](https://github.com/pookie421/tidelight-os/issues/new?template=03-accessibility.yml)

## Try a short keyboard test

1. Open Welcome from the app menu using **Super**, type **Welcome**, and use
   the keyboard to open it. **Ctrl+Esc** also opens the app menu.
2. Move forward with **Tab** and back with **Shift+Tab**. Check that you can
   see focus and that the order follows the layout.
3. Use **Enter** or **Space** to activate the focused control. Try opening a
   settings shortcut and returning to Welcome. Check which control has focus
   when you return.
4. Use **Escape** to close Welcome. Try the same steps at a smaller window
   size or with larger fonts.

## Check the relevant interaction

- Confirm that a screen reader announces the control’s name, role, and state
  where the assistive setup supports it.
- Check that text and focus indicators stay visible against translucent,
  highlighted, and inactive backgrounds.
- Pair color cues with text, shape, or an icon that has an accessible name.
- Test changes with a different GTK theme when the interface has custom styling.
- Check clipping and scrolling at smaller resolutions, with larger fonts,
  and with longer translated text where applicable.

Share the Tidelight version, app or screen, task, step, and result. Add the
assistive tool or settings you used if they help someone reproduce it.
Mention a workaround when you found one. Keep medical information and other
private details out of the report.

For UI patches, verify the original barrier and the same workflow with default
settings. For docs, use meaningful headings, alt text, and descriptive links.
[Design guide](design.md) · [Documentation guide](documentation.md)
