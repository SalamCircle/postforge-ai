# PostForge AI — V2 Pro Unified Edition

<img src="docs/mobile/logo-pro.svg" width="92" alt="PostForge AI logo">

**Research. Create. Publish.**

MIT-licensed, provider-independent LinkedIn publishing and content workspace. One private installation with optional AI integrations and a separate static dashboard. Existing users do not need to reinstall.

## Start here

[![Copy PostForge AI to your own private repository](docs/assets/setup-detail-01-form.svg)](https://github.com/SalamCircle/postforge-ai)

[![Complete visual setup](docs/assets/unified-start.svg)](docs/UNIFIED-SETUP.md)

The Unified Edition source passed offline release checks. On the official repository, choose **Use this template → Create a new repository**, select your own account, choose **Private**, and copy only the default branch. The official repository is already enabled as a GitHub template. Choose **Use this template → Create a new repository**, select your own account and choose **Private**. If GitHub does not show the button, use the [direct template creation form](https://github.com/SalamCircle/postforge-ai/generate) while signed in. The public repository is the shared source and hosted dashboard, not a shared publishing account: its publisher workflow is intentionally skipped there and runs from each user's own private copy. Never add credentials, queue posts or workspace history to the public repository.

## Open the dashboard

[![Open hosted dashboard](docs/assets/unified-nav-app.svg)](https://salamcircle.github.io/postforge-ai/mobile/)

[![Optional website hosting](docs/assets/unified-hosting-nav.svg)](docs/UNIFIED-HOSTING.md)

The official hosted dashboard is the recommended permanent PWA installation. Compatible frontend updates are delivered at the same URL after deployment. Independent self-hosted copies require their own update process. See [continuous updates](docs/CONTINUOUS-UPDATES.md). Self-hosting is optional. To host your own copy, make a second, **Public** copy of this clean template, then choose **Settings → Pages → Deploy from a branch → main → / (root) → Save**. The root entry opens the static dashboard. Never use that public copy as your publishing workspace or add private records or secrets. It includes already-public engine source; for frontend-only hosting use the [website-template branch](https://github.com/SalamCircle/postforge-ai/tree/website-template) or the frontend ZIP from [Releases](https://github.com/SalamCircle/postforge-ai/releases).

## Connect ChatGPT

[![Connect GitHub to ChatGPT](docs/assets/unified-chatgpt.svg)](https://chatgpt.com/plugins/github)

[![Copy the ChatGPT prompts](docs/assets/unified-nav-prompts.svg)](docs/CHATGPT-SETUP.md)

Use ordinary ChatGPT with authorized repository access. No OpenAI API key is required by the publishing engine. Write access and availability vary; read-only users can import drafts. For explicitly authorized recurring delivery, use the [daily reliability procedure](docs/CHATGPT-SETUP.md#7-optional-recurring-daily-publication-explicit-opt-in), with local Python fingerprint fallback, verified index and exact-slot checks. Optional Groq, Tavily and Workers AI require their own supported configuration and quotas.

## Original impact graphics

Create topic-specific graphics with central illustrated artwork, luminous connected cards and two to six readable labels. The local renderer needs no image API; existing editorial graphics remain compatible. Optional AI artwork still requires its explicitly configured provider. See [visual setup](docs/UNIFIED-AUTOMATION.md#impact-graphics-no-image-api).

## Security and activation

Keep the publishing repository private. Use your own LinkedIn developer application, scoped GitHub tokens and Actions secrets. Keep live publishing, timed publishing and integrated AI disabled until you verify the exact account, configuration and intended content. Never add payment details just to bypass limits.

This distribution excludes private publishing records, credentials and private repository history. See [verification](docs/VERIFY.md), [security](SECURITY.md), [licence](LICENSE) and [privacy](https://salamcircle.github.io/postforge-ai/mobile/privacy.html).

[Legacy V1 source](https://github.com/SalamCircle/postforge-ai/tree/v1-legacy) · [Changelog](CHANGELOG.md)
