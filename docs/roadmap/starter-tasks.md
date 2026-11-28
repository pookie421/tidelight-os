# Starter tasks

Pick a task that matches your tools and interests. Search the repository's issues for the topic and propose the smallest useful change when there is no matching issue. Discussions, screenshots, test reports, and designs are contributions too.

| Task | What you need | A useful first contribution |
| --- | --- | --- |
| Read the first-boot instructions as a new user | A browser | Flag one unclear choice or mismatch between the guide and the screen. Suggest wording and give the expected screen title or button label. |
| Check installer wording | A VM or recent screenshots | List the first three places where the live desktop, boot menu, and installer use different terms for the same choice. Record which text comes from upstream. |
| Report the Desktop installation path | x86-64 VM and a blank virtual disk | Complete a Desktop install, eject the ISO, sign in, test browser and updates launchers, and post the image digest and result. |
| Check the offline Minimal browser fallback | x86-64 VM | Open Web Browser without a configured browser and verify that the prompt leads to the package manager. Record the outcome when you close the prompt as well. |
| Check for clipped Welcome text | x86-64 VM | Try a small guest display and a larger system font. Tab through both pages and report the first unreachable control or clipped label. |
| Find mismatched icons or labels | A browser, screenshots, or a VM | Compare one action across Welcome, the launcher, and the app menu. Propose a shared name and icon and say which file changes. |
| Document a physical PC | An x86-64 PC and a spare USB drive | Try the live desktop and report firmware mode, GPU, audio, Wi-Fi, and display results. A live session is enough for this report. |
| Inspect desktop launchers | A source checkout | Check a group of `.desktop` files, verify each points at a known runtime command or installed path, and report the failures with file links. |
| Test a small piece of the image helper | Python 3.9+ | Write a focused fixture for a GRUB layout or installer catalog change. Cover an expected setting and a failed precondition without fetching a full ISO. |
| Outline one Control Center page | A sketch editor or a text document | Show the default view, keyboard order, and how a missing device or service is represented. Start with display or sound. |
| Inventory user-facing text | A browser or source checkout | Identify one group of messages that should be translatable. Suggest how long text and a right-to-left interface should be tested. |
| Inventory package-owned paths | A source checkout | Group one part of the overlay into runtime files, system defaults, and artwork. Note existing permissions and dependencies before proposing package names. |

## Turn an observation into an issue

1. Use a title that describes the task or the behavior people see.
2. Name the affected source file or desktop screen if you know it.
3. Include your environment, the source revision or ISO digest, and the smallest steps to reproduce.
4. State the expected outcome. For a proposed fix, say what someone else should try to confirm it.

For a code change, see [the source map](../development/architecture.md#where-to-make-a-change) and [the fast checks](../development/build.md#check-a-source-change). For a test, use the [report template](../testing/report-template.md). For a design change, start from the [design and compatibility plan](design-and-compatibility.md). Check the [milestone acceptance tests](milestones.md) when the proposal affects an installer, package update, or a whole desktop flow.
