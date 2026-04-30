import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import json
import os
from dotenv import load_dotenv

# טעינת משתני סביבה (למשיכת הטוקן בבטחה)
load_dotenv()

# --- הגדרות בסיסיות ---
# הטוקן נמשך כעת מהגדרות השרת ולא כתוב כאן ישירות
TOKEN = os.getenv("DISCORD_TOKEN")

GUILD_ID = 1491513432736923760         
MANAGER_ROLE_ID = 1491513433215209548
STAFF_ROLE_ID = 1491513433198170307
XP_CHECK_CHANNEL_ID = 1491513434355798017 
MEMBER_ROLE_ID = 1491513433177329718 

WELCOME_CHANNEL_ID = 1491515332324626586 
VERIFIED_EMOJI = "<:verified:1499073729471447082>" 

# מילון רולים לחנות
ROLES_SHOP = {
    "Special": {"id": 1491513432736923766, "price": 4000},
    "Legend": {"id": 1491513432736923767, "price": 10000},
    "Ultimate": {"id": 1491513433152032859, "price": 15000},
    "Points Pro": {"id": 1491513433152032860, "price": 25000},
    "Champion": {"id": 1499040354567983174, "price": 40000},
    "Snowflake": {"id": 1491513433152032862, "price": 60000},
    "Elite": {"id": 1491513433152032863, "price": 80000},
    "Supreme": {"id": 1491513433152032864, "price": 100000},
}

# --- ניהול XP ---
def load_xp():
    if not os.path.exists('users_xp.json'):
        with open('users_xp.json', 'w') as f: json.dump({}, f)
        return {}
    with open('users_xp.json', 'r') as f:
        try: return json.load(f)
        except: return {}

def save_xp(data):
    with open('users_xp.json', 'w') as f: json.dump(data, f, indent=4)

# --- View: עזרה (Help Claim) ---
class HelpClaimView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="טפל", style=discord.ButtonStyle.gray, custom_id="h:claim_unique_v1")
    async def claim_h(self, interaction: discord.Interaction, button: discord.ui.Button):
        staff_role = interaction.guild.get_role(STAFF_ROLE_ID)
        if staff_role not in interaction.user.roles:
            return await interaction.response.send_message("רק צוות יכול לטפל!", ephemeral=True)
        
        button.disabled = True
        button.label = f"Claimed by {interaction.user.name}"
        button.style = discord.ButtonStyle.secondary
        await interaction.response.edit_message(view=self)

# --- View: אימות ---
class SimpleVerifyView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="אמת את עצמך", style=discord.ButtonStyle.primary, emoji=VERIFIED_EMOJI, custom_id="verify:simple_v1")
    async def verify_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(MEMBER_ROLE_ID)
        if role in interaction.user.roles:
            return await interaction.response.send_message("אתה כבר מאומת! ✨", ephemeral=True)
        
        try:
            await interaction.user.add_roles(role)
            await interaction.response.send_message("✨ אומתת בהצלחה!", ephemeral=True)
        except:
            await interaction.response.send_message("❌ תקלה במתן רול.", ephemeral=True)

# --- View: חנות ---
class XPShopSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=k, value=k, description=f"מחיר: {v['price']:,} XP") for k, v in ROLES_SHOP.items()]
        super().__init__(placeholder="בחר רול לקנייה", custom_id="shop:select_v1", options=options)

    async def callback(self, interaction: discord.Interaction):
        role_info = ROLES_SHOP[self.values[0]]
        xp_data = load_xp()
        uid = str(interaction.user.id)
        if xp_data.get(uid, 0) < role_info["price"]:
            return await interaction.response.send_message("❌ אין לך מספיק XP!", ephemeral=True)
        
        role = interaction.guild.get_role(role_info["id"])
        await interaction.user.add_roles(role)
        xp_data[uid] -= role_info["price"]
        save_xp(xp_data)
        await interaction.response.send_message(f"✅ קנית את הרול **{self.values[0]}**!", ephemeral=True)

class XPShopView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(XPShopSelect())

# --- בוט ראשי ---
class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=discord.Intents.all())
    
    async def setup_hook(self):
        self.add_view(SimpleVerifyView())
        self.add_view(HelpClaimView())
        self.add_view(XPShopView())
        await self.tree.sync(guild=discord.Object(id=GUILD_ID))

    async def on_ready(self):
        print(f'--- {self.user} Online | Vibe Legends Bot Ready ---')

bot = MyBot()

# --- אירוע Welcome ---
@bot.event
async def on_member_join(member):
    channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="ברוך הבא לשרת Vibe Legends",
            description=f"שלום {member.mention}!\n בשביל לקבל את הרול **Member** תצטרך לעבור אימות קצר בחדר הווריפי.",
            color=discord.Color.from_rgb(255, 215, 0)
        )
        if member.avatar:
            embed.set_thumbnail(url=member.avatar.url)
        now = discord.utils.utcnow()
        embed.set_footer(text=f"Joined at {now.strftime('%I:%M %p')}") 
        await channel.send(embed=embed)

# --- פקודות ---

@bot.command(name="h")
@commands.cooldown(1, 60, commands.BucketType.user)
async def help_cmd(ctx, *, reason="לא צוינה סיבה"):
    if ctx.author.voice:
        voice_status = f"המשתמש נמצא בשיחה: **{ctx.author.voice.channel.name}**"
    else:
        voice_status = "המשתמש אינו נמצא בשיחה 🔔"

    content = (
        f" <@&{STAFF_ROLE_ID}>,{ctx.author.mention}, **צריך את עזרתכם!❗**  \n"
        f" {voice_status}\n"
        f"**סיבה:** `{reason}`" 
    )
    
    await ctx.send(content=content, view=HelpClaimView())

@help_cmd.error
async def help_cmd_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        seconds = round(error.retry_after)
        await ctx.send(f"⏳ , אתה צריך לחכות עוד **{seconds}** שניות לפני שתוכל לבקש עזרה שוב.")

@bot.command(name="shop")
async def shop_cmd(ctx):
    embed = discord.Embed(
        title="🏪 Vibe Legends XP Shop",
        description=(
            "1. <@&1491513432736923766> - **5,000 XP**\n"
            "2. <@&1491513432736923767> - **10,000 XP**\n"
            "3. <@&1491513433152032859> - **25,000 XP**\n"
            "4. <@&1491513433152032860> - **50,000 XP**\n"
            "5. <@&1491513433152032861> - **75,000 XP**\n"
            "6. <@&1491513433152032862> - **100,000 XP**\n"
            "7. <@&1491513433152032863> - **125,000 XP**\n"
            "8. <@&1491513433152032864> - **150,000 XP**\n\n"
            "-# Developed For Vibe Legends"
        ),
        color=discord.Color.from_rgb(138, 43, 226)
    )
    await ctx.send(embed=embed, view=XPShopView())

@bot.command(name="xp")
async def xp_check(ctx, member: discord.Member = None):
    if ctx.channel.id != XP_CHECK_CHANNEL_ID: return
    member = member or ctx.author
    xp_data = load_xp()
    val = xp_data.get(str(member.id), 0)
    await ctx.send(f"📊 {member.mention}, יש לך **{val:,}** XP.")

@bot.command(name="add")
@commands.has_role(MANAGER_ROLE_ID)
async def add_xp(ctx, amount: int, member: discord.Member):
    xp_data = load_xp()
    uid = str(member.id)
    xp_data[uid] = xp_data.get(uid, 0) + amount
    save_xp(xp_data)
    await ctx.send(f"✅ נוספו {amount:,} XP ל-{member.mention}!")

@bot.event
async def on_message(message):
    if message.author.bot: return
    xp_data = load_xp()
    uid = str(message.author.id)
    xp_data[uid] = xp_data.get(uid, 0) + 2
    save_xp(xp_data)
    await bot.process_commands(message)

# הרצת הבוט
if TOKEN:
    bot.run(TOKEN)
else:
    print("Error: DISCORD_TOKEN not found in Environment Variables!")