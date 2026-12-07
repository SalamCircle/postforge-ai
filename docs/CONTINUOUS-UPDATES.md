# Continuous updates

The recommended permanent installation is https://salamcircle.github.io/postforge-ai/mobile/ . Install the official hosted PWA once and keep your own private publishing repository. Compatible frontend updates preserve the same origin, manifest identity and path. On reopening online the app loads the deployed files. An open app checks same-origin public release metadata on load, focus and every five minutes while visible. Check manually in the footer. No credential or repository details are sent by this check. Never force a reload during active work.

- Official app: save unfinished work before updating. You may need to unlock again or re-enter a token if it was not saved. The encrypted vault, private repository, queue and receipts are not overwritten.
- Independent self-hosted app or ZIP: copies do not update automatically. Switch to the official hosted address (one new connection is needed if the origin changes), or review and replace only your static frontend files. Never replace the private publishing repository.
- Backend changes: a frontend release cannot install workflows in private repositories. Use separate reviewed upgrades with backup, tests and rollback; capability checks prevent unsupported actions.

## Maintainers

The official Pages workflow gates deployment on existing verification and builds only allowlisted public frontend assets with a content-derived build revision. To activate automated deployment, set the public repository's Settings → Pages → Build and deployment → Source → GitHub Actions once. Preserve the existing URL and manifest identity. Verify the first deployment and hosted revision. Private repositories are never deployment sources. Stay within included quotas.

For announcements edit the plain-text announcement string (maximum 500 characters; empty to remove) under postforge_release in docs/mobile/manifest.webmanifest. The builder derives a new revision for actual asset changes, including announcements. For manual distributions bump the source revision consistently in the HTML and manifest. Revert and redeploy tested public source to roll back a faulty release. Never roll back users' data.
