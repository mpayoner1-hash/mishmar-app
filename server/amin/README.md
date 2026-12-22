# Amin server (Smart Amin)

A small Cloudflare Worker between the app and Claude. The app sends the chat and a short summary of the worker's data; the worker adds Amin's instructions and tools, asks Claude (`claude-haiku-5-5` by default), and returns the reply. The Anthropic key stays here as a secret and is never in the app. Nothing is stored.

## Setup (once)

1. **Anthropic**: at console.anthropic.com create an account, add credit under Billing, set a monthly spend limit, and create an API key.
2. **Cloudflare** (free plan is enough): at dash.cloudflare.com create an account, open *Workers & Pages* once and pick a workers.dev name, copy the **Account ID**, then under *My Profile → API Tokens* create a token from the **Edit Cloudflare Workers** template.
3. **GitHub**: in this repository, *Settings → Secrets and variables → Actions → New repository secret*, add:
   - `ANTHROPIC_API_KEY`
   - `CLOUDFLARE_API_TOKEN`
   - `CLOUDFLARE_ACCOUNT_ID`
4. Run the **Deploy Amin server** workflow (Actions tab, or push a change under `server/amin/`). Its summary shows the server address. Put that address in `AI_URL` in `index.html`.

Never paste the keys into a chat or a file in the repository.

## Who gets how much

- Free: 5 smart messages a day. Trial (first 14 days): 20 a day. The app counts these; without a subscription code the server also stops a phone after 25 a day.
- Subscribers: unlimited (server ceiling 300 a day). The app sends its subscription code and the server checks the signature and expiry with the same public key the app uses, so this cannot be faked from the app.
- One user message counts once, however many tool round-trips its answer needs.
- Change the numbers in `worker.js` (`FREE_PER_DAY`, `TRIAL_PER_DAY`); the app picks them up from the server's replies.

## Limits

Per server instance: about 30 requests a minute and 600 a day per address, 20 a minute and 400 a day per phone; at most 40 messages and 90 KB per request; 800 output tokens per reply. Set the monthly limit in the Anthropic console as the real ceiling.

## Model

To use a stronger model, add to `wrangler.toml`:

```toml
[vars]
MODEL = "claude-sonnet-5-5"
```

## Safety

- **Set a monthly spend limit** in the Anthropic Console (Settings → Limits) before you add the key. It is the one limit nobody can get around, whatever happens to the server.
- The server refuses tools it does not know, caps each internet address at 60 messages a day without a subscription code, and stops calling Claude after 4,000 calls a day per server instance (change it with a `DAY_BUDGET` variable).
- Local test pages (`127.0.0.1:8765`) are refused unless you set `ALLOW_LOCAL=1`; never set it in production.
- The app only talks to `*.workers.dev` for Amin. If you move the server to your own domain, add that domain to the app's Content-Security-Policy (`connect-src`) in `index.html`.
