# =========================================
#   بوت أدوات التذاكر - Zyro Store
#   تقييم / طرق الدفع / قوانين / إثبات خاص
# =========================================
import os
import discord
from discord import app_commands
from discord.ext import commands

import config

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)


def is_staff(member: discord.Member) -> bool:
    return any(r.id == config.STAFF_ROLE_ID for r in member.roles)


def logo_file():
    """يرجع ملف شعار المتجر إن كان موجود، يستخدم كـ thumbnail بمعظم الرسائل."""
    if os.path.exists(config.BRAND_LOGO_PATH):
        return discord.File(config.BRAND_LOGO_PATH, filename="zyro_logo.png")
    return None


def apply_brand(embed: discord.Embed, files: list, with_logo_thumbnail: bool = True):
    """يضيف فوتر باسم المتجر + شعار المتجر كـ thumbnail (اختياري)."""
    embed.set_footer(text=config.BRAND_FOOTER)
    if with_logo_thumbnail:
        lf = logo_file()
        if lf:
            files.append(lf)
            embed.set_thumbnail(url="attachment://zyro_logo.png")


# ---------- Modal: التقييم (يكتب رقم من 1-5 + تعليق) ----------
class RatingModal(discord.ui.Modal, title="قيّم تجربتك معنا"):
    rating = discord.ui.TextInput(
        label="تقييمك من 5",
        style=discord.TextStyle.short,
        max_length=1,
        placeholder="اكتب رقم من 1 إلى 5",
        required=True,
    )
    comment = discord.ui.TextInput(
        label="تعليقك (اختياري)",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=300,
        placeholder="اكتب رأيك بتجربتك معنا...",
    )

    async def on_submit(self, interaction: discord.Interaction):
        raw = self.rating.value.strip()
        stars = int(raw) if raw.isdigit() and 1 <= int(raw) <= 5 else 5
        stars_str = "⭐" * stars + "☆" * (5 - stars)

        rating_channel = bot.get_channel(config.RATING_CHANNEL_ID)

        embed = discord.Embed(
            title="🌟 تقييم جديد وصل!",
            description=(
                f"### {stars_str}\n"
                f"┈┈┈┈┈┈┈┈┈┈┈┈┈┈\n"
                f"{self.comment.value or '*بدون تعليق*'}\n"
                f"┈┈┈┈┈┈┈┈┈┈┈┈┈┈"
            ),
            color=config.COLOR_RATING,
            timestamp=interaction.created_at,
        )
        embed.set_author(
            name=interaction.user.display_name,
            icon_url=interaction.user.display_avatar.url,
        )
        embed.add_field(name="👤 العميل", value=interaction.user.mention, inline=True)
        embed.add_field(
            name="🎫 التذكرة",
            value=interaction.channel.mention if interaction.channel else "-",
            inline=True,
        )

        files = []
        # البانر الكبير (خلفية المجرة المتحركة)
        if os.path.exists(config.BRAND_BANNER_PATH):
            embed.set_image(url="attachment://galaxy_banner.gif")
            files.append(discord.File(config.BRAND_BANNER_PATH, filename="galaxy_banner.gif"))
        # شعار Zyro Store كـ thumbnail (بجانب صورة العميل الظاهرة بالـ author)
        apply_brand(embed, files)

        if rating_channel:
            await rating_channel.send(embed=embed, files=files if files else None)

        await interaction.response.send_message("✅ شكراً لك، تم إرسال تقييمك بنجاح!", ephemeral=True)


# ---------- View: أزرار لوحة أدوات التذكرة (تقييم / دفع / قوانين) ----------
class TicketToolsView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="تقييم", emoji="⭐", style=discord.ButtonStyle.success, custom_id="tools_rating")
    async def rating_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RatingModal())

    @discord.ui.button(label="طرق الدفع", emoji="💳", style=discord.ButtonStyle.primary, custom_id="tools_payment")
    async def payment_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title=f"💳 {config.PAYMENT_METHODS_TITLE}",
            description="اختر الوسيلة المناسبة لك 👇",
            color=config.COLOR_PAYMENT,
        )
        for name, value in config.PAYMENT_METHODS:
            embed.add_field(name=f"✦ {name}", value=f"`{value}`", inline=False)
        embed.add_field(name="\u200b", value=f"📌 {config.PAYMENT_METHODS_NOTE}", inline=False)

        files = []
        apply_brand(embed, files)
        if config.PAYMENT_METHODS_IMAGE_URL:
            embed.set_image(url=config.PAYMENT_METHODS_IMAGE_URL)

        await interaction.response.send_message(embed=embed, files=files if files else None)

    @discord.ui.button(label="قوانين نيترو", emoji="📜", style=discord.ButtonStyle.secondary, custom_id="tools_rules")
    async def rules_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title=f"📜 {config.NITRO_RULES_TITLE}",
            description=f"{config.NITRO_RULES_TEXT}\n\n┈┈┈┈┈┈┈┈┈┈┈┈┈┈",
            color=config.COLOR_RULES,
        )
        files = []
        apply_brand(embed, files)
        if os.path.exists(config.NITRO_VIDEO_PATH):
            files.append(discord.File(config.NITRO_VIDEO_PATH))

        await interaction.response.send_message(embed=embed, files=files if files else None)


# ---------- الأمر: /اثبات - رفع صورة إثبات دفع بشكل خاص (لا يظهر بالتذكرة) ----------
@bot.tree.command(name="اثبات", description="ارفع صورة إثبات الدفع بشكل خاص، ما يشوفها أحد بالتذكرة")
@app_commands.describe(الصورة="صورة إثبات الدفع (سكرين شوت التحويل)")
async def submit_proof(interaction: discord.Interaction, الصورة: discord.Attachment):
    if not الصورة.content_type or not الصورة.content_type.startswith("image/"):
        await interaction.response.send_message("⚠️ الملف المرفق لازم يكون صورة.", ephemeral=True)
        return

    proof_channel = bot.get_channel(config.PROOF_CHANNEL_ID)

    embed = discord.Embed(color=config.COLOR_PROOF, timestamp=interaction.created_at)
    embed.set_author(
        name=f"إثبات من {interaction.user.display_name}",
        icon_url=interaction.user.display_avatar.url,
    )
    embed.set_image(url=الصورة.url)
    embed.set_footer(text=config.BRAND_FOOTER)  # نص فقط، بدون شعار عشان تبقى الرسالة بسيطة

    if proof_channel:
        await proof_channel.send(embed=embed)

    await interaction.response.send_message(
        "✅ تم استلام إثبات الدفع بنجاح (خاص تماماً، ما شافه أحد بالتذكرة).",
        ephemeral=True,
    )


# ---------- الأمر: /قائمة - ينشر لوحة الأدوات داخل التذكرة (للإدارة فقط) ----------
@bot.tree.command(name="قائمة", description="نشر قائمة الأدوات (تقييم / طرق الدفع / قوانين) داخل التذكرة")
async def show_panel(interaction: discord.Interaction):
    if not is_staff(interaction.user) and not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("⛔ هذا الأمر مخصص للإدارة/الستريتر فقط.", ephemeral=True)
        return

    embed = discord.Embed(
        title=f"✦ خدمات {config.STORE_NAME} ✦",
        description=(
            "┈┈┈┈┈┈┈┈┈┈┈┈┈┈\n"
            "⭐ **تقييم** — قيّم تجربتك معنا\n"
            "💳 **طرق الدفع** — شوف وسائل الدفع المتاحة\n"
            "📜 **قوانين نيترو** — اطّلع على القوانين قبل الطلب\n"
            "┈┈┈┈┈┈┈┈┈┈┈┈┈┈\n"
            "💡 لإرسال إثبات الدفع استخدم الأمر `/اثبات` (خاص تماماً)"
        ),
        color=config.COLOR_PANEL,
    )
    files = []
    apply_brand(embed, files)

    await interaction.response.send_message(embed=embed, view=TicketToolsView(), files=files if files else None)


@bot.event
async def on_ready():
    bot.add_view(TicketToolsView())
    try:
        synced = await bot.tree.sync()
        print(f"✅ تم تسجيل {len(synced)} أمر سلاش")
    except Exception as e:
        print(f"⚠️ خطأ بمزامنة الأوامر: {e}")
    print(f"✅ البوت شغال: {bot.user}")


if __name__ == "__main__":
    bot.run(config.TOKEN)
