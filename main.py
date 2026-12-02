"""Discord Ticket bot — one file, 24 interface languages.

Language priority for anything a user sees:
    1. the user's own choice (/language or the 🌐 button)
    2. the server's default language (/setup <language>)
    3. the language of the panel the user clicked
    4. Discord's locale for that user
"""

import asyncio
import io
import os
import re
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands
from discord.ui import Button, Select, View

from i18n import (DEFAULT_LANG, LANGUAGES, Translator, choices, is_supported,
                  label, resolve_lang)
from store import Prefs

# --------------------------------------------------------------------------
# Configuration — set these with environment variables (.env) or edit below.
# --------------------------------------------------------------------------
def _load_dotenv(path: Path = Path(__file__).with_name(".env")) -> None:
    """Load KEY=VALUE lines from .env without any extra dependency."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()



def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    return int(raw) if raw else 0


TOKEN = os.getenv("DISCORD_TOKEN", "YOUR_TOKEN_BOT")
GUILD_ID = _env_int("GUILD_ID", 1419282589105000541)          # Server ID
ADMIN_ROLE_ID = _env_int("ADMIN_ROLE_ID", 1421730357991968818)  # Admin role that sees tickets
ADMIN_CHANNEL_ID = _env_int("ADMIN_CHANNEL_ID", 1422224061819256883)  # Log / alert channel
CATEGORY_ID = _env_int("CATEGORY_ID", 1421731612881846355)     # 0 = no category

TICKET_KEYS = ("buy1", "buy2", "admin")
BUTTON_STYLES = {
    "buy1": discord.ButtonStyle.primary,
    "buy2": discord.ButtonStyle.success,
    "admin": discord.ButtonStyle.danger,
}
BUTTON_EMOJI = {"buy1": "🛒", "buy2": "🛍️", "admin": "🛡️"}
BUTTON_DOT = {"buy1": "🔵", "buy2": "🟢", "admin": "🔴"}

prefs = Prefs()

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)


def lang_for(user: discord.abc.User, guild: discord.Guild | None = None,
             fallback: str | None = None, locale: str | None = None) -> str:
    """Resolve which language to use for a person."""
    for candidate in (
        prefs.user_lang(user.id),
        prefs.guild_lang(guild.id) if guild else None,
        fallback,
        locale,
        getattr(user, "locale", None),
    ):
        if candidate:
            return resolve_lang(candidate)
    return DEFAULT_LANG


def safe_name(text: str) -> str:
    slug = re.sub(r"[^a-z0-9\-]", "-", text.lower())
    return re.sub(r"-{2,}", "-", slug).strip("-")[:90] or "user"


# --------------------------------------------------------------------------
# Language picker
# --------------------------------------------------------------------------
class LanguageSelect(Select):
    def __init__(self, current: str):
        self.current = current
        super().__init__(
            placeholder=Translator(current)("lang_placeholder"),
            options=[
                discord.SelectOption(label=text, value=code, default=(code == current))
                for code, text in choices()[:25]
            ],
            min_values=1,
            max_values=1,
        )

    async def callback(self, interaction: discord.Interaction):
        lang = self.values[0]
        prefs.set_user_lang(interaction.user.id, lang)
        tr = Translator(lang)

        await interaction.response.edit_message(
            content=tr("lang_set", lang=label(lang)), view=None
        )
        # Show the ticket panel again, now in the chosen language.
        embed = discord.Embed(
            title=tr("panel_title"), description=tr("panel_description"),
            color=discord.Color.blurple(),
        )
        await interaction.followup.send(
            embed=embed, view=TicketPanelView(lang), ephemeral=True
        )


class LanguageView(View):
    def __init__(self, current: str):
        super().__init__(timeout=180)
        self.add_item(LanguageSelect(current))


# --------------------------------------------------------------------------
# Close ticket
# --------------------------------------------------------------------------
CLOSE_ID = "close_ticket"


def _build_transcript(messages, tr) -> str:
    lines = []
    for m in messages:
        body = m.content or ""
        if m.attachments:
            names = ", ".join(a.filename for a in m.attachments)
            body = f"{body} [attachments: {names}]".strip()
        if body:
            lines.append(f"[{m.created_at:%Y-%m-%d %H:%M}] {m.author}: {body}")
    return "\n".join(lines) if lines else tr("transcript_empty")


class CloseTicketView(View):
    def __init__(self, lang: str = DEFAULT_LANG):
        super().__init__(timeout=None)
        button = Button(
            label=Translator(lang)("btn_close"),
            style=discord.ButtonStyle.danger,
            custom_id=CLOSE_ID,
            emoji="🔒",
        )
        button.callback = self.close
        self.add_item(button)

    async def close(self, interaction: discord.Interaction):
        channel = interaction.channel
        fallback = lang_for(interaction.user, interaction.guild, locale=interaction.locale)
        lang = _ticket_lang(channel) or fallback
        tr = Translator(lang)

        if not getattr(channel, "name", "").startswith("ticket-"):
            await interaction.response.send_message(tr("err_not_ticket"), ephemeral=True)
            return

        await interaction.response.send_message(tr("msg_closing"), ephemeral=True)
        await asyncio.sleep(1)

        messages = [m async for m in channel.history(limit=1000, oldest_first=True)]
        transcript = _build_transcript(messages, tr)
        owner = _ticket_owner(channel) or tr("unknown")

        admin_channel = bot.get_channel(ADMIN_CHANNEL_ID) if ADMIN_CHANNEL_ID else None
        if admin_channel:
            embed = discord.Embed(
                title=tr("embed_closed", channel=channel.name),
                color=discord.Color.red(),
            )
            embed.add_field(name=tr("field_closed_by"), value=interaction.user.mention, inline=True)
            embed.add_field(name=tr("field_owner"), value=owner, inline=True)
            embed.add_field(
                name=tr("field_transcript"),
                value=tr("transcript_file", count=len(messages))[:1024],
                inline=False,
            )
            file = discord.File(
                io.BytesIO(transcript.encode("utf-8")),
                filename=f"transcript-{channel.name}.txt",
            )
            try:
                await admin_channel.send(embed=embed, file=file)
            except discord.HTTPException:
                await admin_channel.send(embed=embed)

        try:
            await channel.delete(reason=f"Ticket closed by {interaction.user} ({interaction.user.id})")
        except discord.HTTPException:
            pass


def _ticket_meta(channel) -> dict[str, str]:
    """Read the machine-readable part of a ticket channel topic."""
    topic = getattr(channel, "topic", None) or ""
    return dict(re.findall(r"(\w+):([\w\-]+)", topic))


def _ticket_lang(channel) -> str | None:
    lang = _ticket_meta(channel).get("lang")
    return resolve_lang(lang) if lang in LANGUAGES else None


def _ticket_owner(channel) -> str | None:
    owner_id = _ticket_meta(channel).get("owner", "")
    return f"<@{owner_id}>" if owner_id.isdigit() else None


# --------------------------------------------------------------------------
# Ticket panel
# --------------------------------------------------------------------------
class TicketPanelView(View):
    def __init__(self, lang: str = DEFAULT_LANG):
        super().__init__(timeout=None)
        self.lang = resolve_lang(lang)
        tr = Translator(self.lang)

        for order, key in enumerate(TICKET_KEYS, start=1):
            button = Button(
                label=tr(f"btn_{key}"),
                style=BUTTON_STYLES[key],
                custom_id=f"ticket_{key}",
                emoji=BUTTON_DOT[key],
                row=0,
            )
            button.callback = self._make_handler(key)
            self.add_item(button)

        lang_button = Button(
            label=tr("btn_language"),
            style=discord.ButtonStyle.secondary,
            custom_id="ticket_language",
            row=1,
        )
        lang_button.callback = self.open_language
        self.add_item(lang_button)

    def _make_handler(self, key: str):
        async def handler(interaction: discord.Interaction):
            await self.create_ticket(interaction, key)
        return handler

    async def open_language(self, interaction: discord.Interaction):
        lang = lang_for(interaction.user, interaction.guild, self.lang, locale=interaction.locale)
        await interaction.response.send_message(
            Translator(lang)("lang_title"),
            view=LanguageView(lang),
            ephemeral=True,
        )

    async def create_ticket(self, interaction: discord.Interaction, key: str):
        guild, user = interaction.guild, interaction.user
        if guild is None:
            return
        lang = lang_for(user, guild, self.lang)
        tr = Translator(lang)
        title, hint = tr(f"{key}_title"), tr(f"{key}_hint")

        existing = _find_open_ticket(guild, user)
        if existing:
            await interaction.response.send_message(
                tr("err_already_open", channel=existing.mention), ephemeral=True
            )
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                attach_files=True,
            ),
        }
        admin_role = guild.get_role(ADMIN_ROLE_ID) if ADMIN_ROLE_ID else None
        if admin_role:
            overwrites[admin_role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                manage_channels=True,
            )
        me = guild.me
        if me:
            overwrites[me] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, manage_channels=True,
                read_message_history=True,
            )

        category = guild.get_channel(CATEGORY_ID) if CATEGORY_ID else None
        topic = (
            f"{tr('ticket_topic', user=str(user), type=title)} | "
            f"owner:{user.id} type:{key} lang:{lang}"
        )

        try:
            channel = await guild.create_text_channel(
                name=f"ticket-{safe_name(user.name)}",
                category=category if isinstance(category, discord.CategoryChannel) else None,
                overwrites=overwrites,
                topic=topic[:1024],
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "❌ I need the **Manage Channels** permission to create tickets.",
                ephemeral=True,
            )
            return
        except discord.HTTPException:
            await interaction.response.send_message(
                "❌ Could not create the ticket channel. Please try again.", ephemeral=True
            )
            return

        await interaction.response.send_message(
            tr("msg_created", channel=channel.mention), ephemeral=True
        )

        embed = discord.Embed(
            title=tr("welcome_title", emoji=BUTTON_EMOJI[key], type=title),
            description=f"{tr('welcome_desc', user=user.mention, hint=hint)}\n\n{tr('staff_reply')}",
            color=discord.Color.green(),
        )
        await channel.send(
            content=user.mention,
            embed=embed,
            view=CloseTicketView(lang),
        )

        admin_channel = bot.get_channel(ADMIN_CHANNEL_ID) if ADMIN_CHANNEL_ID else None
        if admin_channel:
            try:
                await admin_channel.send(
                    tr("notify_new_ticket", channel=channel.mention, user=user.mention, type=title)
                )
            except discord.HTTPException:
                pass


def _find_open_ticket(guild: discord.Guild, user: discord.abc.User):
    marker = f"owner:{user.id}"
    fallback = f"ticket-{safe_name(user.name)}"
    legacy = []
    for channel in guild.text_channels:
        topic = channel.topic or ""
        if marker in topic:
            return channel
        if channel.name == fallback:
            legacy.append(channel)
    return legacy[0] if legacy else None


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------
def panel_embed(lang: str) -> discord.Embed:
    tr = Translator(lang)
    return discord.Embed(
        title=tr("panel_title"), description=tr("panel_description"),
        color=discord.Color.blurple(),
    )


@bot.event
async def on_ready():
    for code in LANGUAGES:
        bot.add_view(TicketPanelView(code))
        bot.add_view(CloseTicketView(code))
    try:
        if GUILD_ID:
            guild = discord.Object(id=GUILD_ID)
            bot.tree.copy_global_to(guild=guild)
            await bot.tree.sync(guild=guild)
        else:
            await bot.tree.sync()
    except discord.HTTPException as exc:
        print(f"⚠️  Slash command sync failed: {exc}")
    print(Translator(prefs.guild_lang(GUILD_ID) or DEFAULT_LANG)("online", name=bot.user))


@bot.command(name="setup")
@commands.has_permissions(administrator=True)
async def setup_prefix(ctx: commands.Context, language: str | None = None):
    lang = resolve_lang(language) if language else resolve_lang(
        prefs.guild_lang(ctx.guild.id) or DEFAULT_LANG
    )
    if language and not is_supported(language):
        await ctx.send(Translator(lang)("err_bad_lang", lang=language,
                                       list=", ".join(LANGUAGES)))
        return
    prefs.set_guild_lang(ctx.guild.id, lang)
    await ctx.send(embed=panel_embed(lang), view=TicketPanelView(lang))


@setup_prefix.error
async def setup_prefix_error(ctx: commands.Context, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send(Translator(lang_for(ctx.author, ctx.guild))("err_admin_only"))


@bot.command(name="language", aliases=["lang"])
async def language_prefix(ctx: commands.Context):
    lang = lang_for(ctx.author, ctx.guild)
    message = await ctx.send(Translator(lang)("lang_title"), view=LanguageView(lang))
    try:
        await message.delete(delay=120)
    except discord.HTTPException:
        pass


@bot.tree.command(name="setup", description="Post the support ticket panel")
@app_commands.describe(language="Interface language for the panel")
@app_commands.choices(
    language=[app_commands.Choice(name=text, value=code) for code, text in choices()[:25]]
)
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def setup_slash(interaction: discord.Interaction, language: app_commands.Choice[str] | None = None):
    lang = resolve_lang(language.value) if language else lang_for(
        interaction.user, interaction.guild
    )
    if interaction.guild:
        prefs.set_guild_lang(interaction.guild.id, lang)
    await interaction.response.send_message(embed=panel_embed(lang), view=TicketPanelView(lang))


@bot.tree.command(name="language", description="Choose the language of the interface")
async def language_slash(interaction: discord.Interaction):
    lang = lang_for(interaction.user, interaction.guild, locale=interaction.locale)
    await interaction.response.send_message(
        Translator(lang)("lang_title"), view=LanguageView(lang), ephemeral=True
    )


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    tr = Translator(lang_for(interaction.user, interaction.guild, locale=interaction.locale))
    if isinstance(error, app_commands.MissingPermissions):
        message = tr("err_admin_only")
    else:
        message = f"❌ {error}"
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


if __name__ == "__main__":
    if not TOKEN or TOKEN == "YOUR_TOKEN_BOT":
        raise SystemExit("Set DISCORD_TOKEN (environment variable) or edit TOKEN in main.py.")
    bot.run(TOKEN)
