# Desktop design and compatibility plan

Use this plan when reviewing a shell, settings, branding, or packaging proposal. It describes the target for the project-owned desktop.

## Make everyday actions predictable

- Put app search, running apps, notifications, connection quality, audio, and session actions within easy reach. Choose labels and icons that match between the taskbar, launcher, Hub, and Software.
- Use original Tidelight silhouettes, colors, and motion. Keep the controls and original artwork recognizable across app and system surfaces.
- Define typography, spacing, component states, light and dark colors, and accessible focus in one reference that screenshots and prototypes can use. Test inactive windows and disabled controls as well as the default state.
- Let people complete everyday flows without a mouse. Keep focus visible, name controls for screen readers, preserve a legible layout with larger text, and provide a reduced-motion setting for animated transitions.
- Design for a small screen and more than one monitor. Preserve open work when the primary display changes. Make a risky display change reversible if a screen goes blank.

## Own the desktop experience

Evaluate taskbar pinning, window grouping, multi-monitor behavior, and X11 session integration. Document how someone can start an alternate session if their Tidelight desktop fails.

Use a shared navigation model for preferences in Hub. Begin with display and audio because they exercise device discovery and live changes. Add Wi-Fi, accessibility, and updates through stable system interfaces, delegating privileged actions to the relevant services. Define how to represent pending, success, canceled, and failed changes. Provide read-only or help states where the backend cannot apply a setting.

Keep the Hub home page focused on everyday tasks. Let users open Help independently of their sign-in preference.

## Own the distro identity and lifecycle

Keep live and installed release metadata consistent. Test the installer, updater, and applications that inspect the release codename. Use the release metadata as the source of truth for Hub's About page. [os-release field definitions](https://www.freedesktop.org/software/systemd/man/latest/os-release.html)

Put Tidelight defaults, desktop components, and artwork under package ownership. Keep the regular Ubuntu archive and security update path for inherited packages. Limit the Tidelight repository to project components and check that its package publication cannot silently replace Ubuntu base packages. Authenticate repository metadata with a project key scoped through APT's `Signed-By` option. Test key migration and recovery before enabling the archive by default. [APT archive authentication](https://manpages.debian.org/testing/apt/apt-secure.8.en.html)

Check the Calamares installer for offline install, cancellation, disk selection and summary, user setup, and accessibility. Start with a disposable VM even when a physical hardware report motivated the work.

## Check compatibility as part of design

| Scenario | What to observe |
| --- | --- |
| Keyboard, screen reader, and larger text | Every action has a visible focus state or readable name, and controls stay reachable. |
| 1024×768 and a scaled display | Important actions stay visible or reachable by scrolling. Dialogs remain readable with 125% and 200% scaling where available. |
| External display or changed primary monitor | The taskbar stays reachable, windows are recoverable, and the wallpaper change preserves user choices. |
| Audio device unplugged, no network, canceled authorization | The control updates its state and explains how to retry or choose another device. |
| App installed or removed | Search and pinning remain usable, and opening a missing default app produces an actionable message. |
| Upgrade with user customization | Favorites, shortcuts, appearance, and Hub preferences survive. The installed packages report a coherent version afterward. |
| Shell restart or failed desktop package update | The user can recover a usable session with the documented steps. |

Compatibility reports for Secure Boot, proprietary drivers, dual boot, disk encryption, touch input, or additional processor families need dedicated tests for the exact advertised configuration.
