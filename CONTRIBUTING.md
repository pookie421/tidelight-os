# Contributing to Tidelight OS

You can help Tidelight by improving a guide, documenting a hardware result,
reviewing an interface, or changing code. A small contribution is welcome.

## Pick a contribution

| I would like to… | Start here |
| --- | --- |
| Try a small, self-contained task | [First tasks](docs/contributing/first-tasks.md) |
| Fix an app, desktop setting, or image build | [Code and builds](docs/contributing/code.md) |
| Improve a guide or write a missing one | [Documentation](docs/contributing/documentation.md) |
| Improve the visual design or contribute artwork | [Design](docs/contributing/design.md) |
| Report or fix an access barrier | [Accessibility](docs/contributing/accessibility.md) |
| Test in a virtual machine or on hardware | [Testing](docs/contributing/testing.md) |
| Review wording or help prepare translations | [Translation](docs/contributing/translation.md) |
| Propose a larger change | [Roadmap](docs/roadmap/README.md) |
| Get help or report a problem | [Support](SUPPORT.md) |

## Make your first contribution

1. Pick one small change. Search existing issues and pull requests for related
   work. For a larger change, open a **Feature proposal** first and describe
   the workflow you want to improve. [Issues](https://github.com/pookie421/tidelight-os/issues) · [Pull requests](https://github.com/pookie421/tidelight-os/pulls)
2. For a small documentation edit, open the file on GitHub, select the pencil
   icon, preview the edit, and propose it from your fork. [GitHub’s guide to editing files](https://docs.github.com/en/repositories/working-with-files/managing-files/editing-files)
3. For local work, select **Fork**, clone your fork, and make a branch. Copy
   the clone URL from the **Code** menu on your fork.

   ```sh
   git clone YOUR_FORK_URL
   cd tidelight-os
   git switch -c fix/welcome-keyboard-focus
   ```

   Replace `YOUR_FORK_URL` with the copied URL and use the directory Git
   created if your fork has a different name.

4. Make the change, run checks that match its scope, and update any affected
   guide. Use `git diff` to review the changes before staging the intended
   files. Keep generated ISOs and VM disks on your computer.
5. Commit the change, push the branch to your fork, and open a pull request
   against Tidelight’s default branch. Share what changed, how you tested it,
   and what still needs checking. [GitHub’s guide to pull requests from forks](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/creating-a-pull-request-from-a-fork)

For hardware results, feature requests, and support reports, you can open an
issue without a fork. Draft pull requests are useful when you need feedback
before your change is ready.

## Review checklist

- Connect the change to one user problem or development need.
- Include steps to check the result. A screenshot helps with visual changes.
- State which Tidelight version, install profile, and environment you tested
  when they affect the result. Mention any relevant checks still pending.
- Include the source and license or permission for artwork and other imported
  material. Keep required copyright and attribution notices with that material.
- Review logs and images for private information before posting them.

Follow the [Code of Conduct](CODE_OF_CONDUCT.md). For a suspected security
issue, follow the [Security Policy](SECURITY.md). For other guides, see the
[documentation index](docs/README.md).
