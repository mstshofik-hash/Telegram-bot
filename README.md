# Telegram referral & support bot

Python 3.10+; standard library only. Long polling, SQLite persistent storage. No external dependencies.

## Setup
1. Create a bot with @BotFather and obtain its token. Keep it secret.
2. Set environment variables `BOT_TOKEN` (required), `OWNER_ID` (default 8350956429), and optionally `DB_PATH` (default bot.db).
3. Run `python bot.py`. Start the bot from the owner account first, then send `/admin`.
4. In Admin Panel > Welcome / Messages set Website URL and welcome text. In Official Channel set Channel URL and message. In Redeem Management set code and target (default 10). Configure buttons and messages as desired.
5. Keep only one polling instance running. The process must stay running. On Railway use a persistent volume for DB_PATH (e.g. /data/bot.db) and mount the volume at /data; ephemeral disks lose data on redeploy. Free hosting availability and uptime vary. Use the included Dockerfile or start command `python bot.py`. Do not commit your token or database.

## Behavior
New users submit their website username. Admin manually checks it and approves/rejects in the panel or via the notification. Pending and approved names are unique, case-insensitively; rejection releases the name. A referral counts only after approval. One Telegram account can only be referred once, on first start. The same code is shown to everyone after the target; Telegram copy button requires a compatible client. Admin can edit code, target, texts, button names/styles, broadcast, ban/unban, and reply to copied support messages. Telegram controls actual button style support; older clients may display default colors. Admin is the OWNER_ID only. The bot does not verify website accounts automatically; admin must verify them manually. Do not request passwords or sensitive credentials.

Admin commands: /admin, /cancel. Broadcast copies the next message (including media) to all non-banned users. To answer support, reply to the copied message in the owner's private chat. Only users who have started the bot can receive messages. Pending and banned lists are paginated in groups of 50. Back up the SQLite database securely. Use /cancel to exit an admin edit.

This is a starter implementation; test with your own bot and test accounts before production. Telegram API rate limits, hosting and network issues can affect delivery. Do not share your bot token.

## Premium button emoji (updated)
In /admin > Button Management select a button, then Set Premium Emoji. Send one custom emoji as a message (not a sticker), or its numeric custom_emoji_id. The bot checks the ID via getCustomEmojiStickers. Use Remove Emoji to clear it. Supported buttons include the three main keyboard buttons, Create Account, Join Channel and Copy Redeem Code. Set button styles separately in the same menu. Use /start again to refresh the reply keyboard after changes. Telegram requires the bot owner's active Premium subscription (or an eligible Fragment username); the client must support the feature. See https://core.telegram.org/bots/api#keyboardbutton . Telegram may show a fallback or omit an icon if not eligible. Premium emoji is an icon before the button label, not arbitrary inline text styling.

## Support sessions and custom emoji
When a verified user opens Live Support, the keyboard switches to END Live. Until the user ends the session, other menu commands are blocked. Up to 10 messages can be sent without an owner reply; a successful owner reply resets the counter. Further messages are blocked with a warning until a reply arrives. Ending a session resets the counter. The session and count persist in SQLite. This limit is per session, not a global rate limit; ending and reopening starts a new session.

When editing a text message in the admin panel, send the actual custom emoji in the text (not a screenshot or sticker). Telegram message entities, including custom emoji IDs, are saved with the text and sent back with supported user-facing messages. Broadcast and support replies use copyMessage. Existing saved messages must be re-entered to capture entities. Telegram eligibility and client support still apply; Telegram may render fallback emoji. Button icons are configured separately in Button Management.
