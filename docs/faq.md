# FAQ

**Can this trade live / connect to my broker or exchange?**
No. There is deliberately no broker code. The paper trader simulates
fills from a feed; wiring real orders is your responsibility and risk.

**Will these strategies make money?**
Nobody can promise that, and this repo does not. On the seeded
synthetic series in the README every strategy lost money (less than
buy-and-hold in a falling synthetic market). That is the honest result.

**How do I use my own data?**
`atillai-tradebot --csv data.csv run` with header
`date,open,high,low,close,volume`.

**Why do signals fill on the next bar's open?**
To prevent look-ahead bias: a signal computed from bar i's close cannot
trade at bar i's prices.

**How do alerts work?**
Dry-run by default: messages are recorded, nothing is sent. Set
`dry_run=False` plus `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` env vars
(or a webhook URL) to actually send. Never commit credentials.
