# Part 3 — Web workspace and approvals

## Step 7 — Optional: publish, open or install the web app

[![Publish your web dashboard](assets/unified-hosting-nav.svg)](UNIFIED-HOSTING.md)

If you prefer your own website, complete the visual GitHub Pages guide above before opening your own dashboard. Otherwise use the existing hosted client when available; no personal Pages deployment is necessary.

[![Open PostForge AI on desktop or mobile](assets/install-web-app-form.svg)](https://salamcircle.github.io/postforge-ai/mobile/)


Use Chrome or Edge on desktop, Chrome on Android or Safari on iOS. Install app / Add to Home Screen if offered; otherwise use the browser. No Python or local server needed. Self-host only the clean frontend as described above; never expose the private publishing repository. For your own site, use its actual Pages URL instead of the shared app links in this guide.

## Step 8 — Connect your workspace with one token

**[Create your GitHub workspace token — suggested permissions prefilled](https://github.com/settings/personal-access-tokens/new?name=PostForge%20AI%20Workspace&description=Private%20PostForge%20workspace%20access&contents=read&actions=write&expires_in=30)**

[![Illustrative GitHub token form: select one private repository and review the required permissions](assets/v2-token-setup-form.svg)](https://github.com/settings/personal-access-tokens/new?name=PostForge%20AI%20Workspace&description=Private%20PostForge%20workspace%20access&contents=read&actions=write&expires_in=30)

The link opens GitHub's fine-grained token form with a suggested name, description, 30-day expiry, Contents read and Actions write. Metadata read is automatic. You must still select the correct resource owner and **Only select repositories → your own private PostForge repository**.

| Repository permission | Required selection |
| --- | --- |
| Contents | Read-only |
| Metadata | Read-only (automatic) |
| Actions | Read and write |
| All other permissions | No access |

Review the settings, generate the token and copy it privately. No second token is needed for normal editing. A combined token can dispatch other workflows in this repository; use a trusted device and short expiry. GitHub may require organisation approval. The illustration is a guide, not a live screenshot.

[![Connect to your private workspace](assets/v2-workspace-connect-form.svg)](https://salamcircle.github.io/postforge-ai/mobile/)

Enter owner/repository, token, main, and choose Remember encrypted connection with a unique device passphrase of at least 12 characters. Leave Start with editing enabled unticked for viewing mode. Never paste LinkedIn or AI keys.

## Step 9 — Enable or disable editing

[![Enable editing with the same passphrase](assets/v2-edit-session-form.svg)](https://salamcircle.github.io/postforge-ai/mobile/)

More → Workspace settings → Enable editing → enter the same device passphrase → Enable editing. No second token or app timer. Disable editing in one click; disconnect or reload returns to viewing mode. GitHub expiry and revocation still apply. The toggle is not a GitHub permission boundary; an already submitted workflow may continue. Existing read-only tokens still work for viewing; change their GitHub permissions to Actions read/write or choose the optional advanced separate-token mode.

[![Create a draft](assets/v2-compose-form.svg)](https://salamcircle.github.io/postforge-ai/mobile/)


Save draft only. Use Approval to inspect exact content, sources, image and schedule; approve, then queue. Publish now is a separate confirmed action and requires live publication enabled. Verify receipt and real post. ChatGPT users can use Research & AI → Prepare AI brief or Import drafts. The local branded graphic renderer is included without additional image keys.

[![Open AI and automation setup](assets/unified-nav-automation.svg)](UNIFIED-AUTOMATION.md)

[![Return to complete setup](assets/unified-nav-home.svg)](UNIFIED-SETUP.md)

## Restore access after an update or token expiry

Use the original official installed app or browser profile. A token saved only in memory is lost on reload; encrypted saved connections are device/browser-specific. If the login vault is missing or a token has expired, choose Log in → Reconnect existing workspace, then open the token permissions guide. Reuse your existing private repository and [create a replacement fine-grained token with the same suggested permissions](https://github.com/settings/personal-access-tokens/new?name=PostForge%20AI%20Workspace&description=Private%20PostForge%20workspace%20access&contents=read&actions=write&expires_in=30). Save an encrypted connection on a trusted device if desired. No repeat LinkedIn setup is required. Revoke an old token once it is confirmed unused. Do not clear browser data to troubleshoot an update. The advanced separate-token mode remains optional.
