# Import Libraries
import discord, os, random, aiohttp, asyncio, json, base64, re, sys, speech_recognition, io, requests, traceback
from pathlib import Path
from discord.ext import commands
from discord import app_commands
from datetime import datetime
from dotenv import load_dotenv
from zoneinfo import ZoneInfo
from pydub import AudioSegment
from types import SimpleNamespace
from PIL import Image, UnidentifiedImageError
from urllib.parse import urlsplit
from base64 import b64decode

# Load dotEnv and Keys
load_dotenv(Path(".") / ".env", override=True) # Supprot for QuteTea Qettle
with open("config.json", "r") as f:
    config = json.load(f)

def mentionfromtoken(BOT_TOKEN):
    tokb64 = BOT_TOKEN.split(".")[0]
    botId = base64.b64decode(tokb64 + "==")
    return f"<@{int(botId)}>!"

# Load Config Keys
BOT_TOKEN = os.getenv("BOT_TOKEN")
API_KEY = os.getenv("API_KEY")
startup_time = None

def load_config(config, BOT_TOKEN):
    botName = config.get("botName", "QuteTea AI Qup")
    botPrefix = config.get("botPrefix", mentionfromtoken(BOT_TOKEN))
    if config.get("ownerIds"):
        own = config.get("ownerIds")[0]
        owns = config.get("ownerIds")
    elif config.get("ownerId"):
        own = config.get("ownerId")
        owns = [own]
    else:
        own = "422195092225261568"
        owns = ["422195092225261568"]

    data = {
        "modelURL": config.get("modelURL", "http://127.0.0.1:9931/v1/chat/completions"),
        "Model": config.get("Model", "llama3.2:latest"),
        "ownerIds": owns,
        "ownerId": own,
        "botName": botName,
        "botPrefix": botPrefix,
        "status": config.get("status", f"use {botPrefix}help"),
        "mainPrompt": config.get("mainPrompt", "You are a Template bot for QuteTea with a default config. Your name is set to {bot_name}.").replace("{bot_name}", botName),
        "knowledge": "\n".join(fact.replace("{bot_name}", botName) for fact in config.get("knowledge", [])),
        "likes": config.get("likes", "").replace("{bot_name}", botName),
        "dislikes": config.get("dislikes", "").replace("{bot_name}", botName),
        "appearance": config.get("appearance", "").replace("{bot_name}", botName),
        "responseSetup": config.get("responseSetup", "Keep your responses natural and human-like. Avoid technical jargon about memory or processing, don't say things like 'I have you in my knowledge database' or 'I stored information about you.' Instead, talk as if you're a real person chatting casually.").replace("{bot_name}", botName),
        "sampleConvo": config.get("sampleConvo", "").replace("{bot_name}", botName),
        "age": config.get("age", ""),
        "errorMessage": config.get("errorMessage", "{bot_name} has encountered an error. please say that again").replace("{bot_name}", botName),
        "stmSize": max(1, int(config.get("stmSize", 50)) - 2),
        "timezone": config.get("timezone", False),
        "noNSFW": config.get("noNSFW", True),
        "summarizeChance": config.get("summarizeChance", 0.02),
        "freewillToggle": config.get("freewillToggle", False),
        "freewillReactChance": config.get("freewillReactChance", 0.05),
        "freewillRespondChance": config.get("freewillRespondChance", 0.03),
        "freewillKeywords": config.get("freewillKeywords", {}),
        "replyChainLimit": config.get("replyChainLimit", 5),
        "temperature": config.get("temperature", 0.7),
        "repeatPenalty": config.get("repeatPenalty", 1.2),
        "wackmsg": config.get("wackmsg", "Short term memory cleared."),
        "sleepmsg": config.get("sleepmsg", "Long term memory saved."),
        "toolongmsg": config.get("toolongmsg", "This conversation has gotten too long. Please start a new one."),
        "top_k": config.get("top_k", 50),
        "top_p": config.get("top_p", 0.9),
        "emojis": config.get("emojis", {}),
        "subs": config.get("subs", {}),
        "ollama": config.get("ollama", False),
        "image_support": config.get("image_support"),
        "strict_memory": config.get("strict_memory", False),
        "read_bot_messages": config.get("read_bot_messages", True),
        "wackPermCheck": config.get("wackPermCheck", True),
        "reasoning_effort": config.get("reasoning_effort", "none"),
    }

    image_support = config.get("image_support")

    if image_support is None:
        try:  # assumes llama-server
            modelURL = config.get("modelURL", "http://127.0.0.1:9931/v1/chat/completions")

            parsed = urlsplit(modelURL)
            burl = f"{parsed.scheme}://{parsed.netloc}"

            response = requests.get(f"{burl}/models", timeout=5)
            response.raise_for_status()
            modeldata = response.json()
            cfgmodel = config.get("Model", "llama3.2:latest")

            for model in modeldata.get("data", []):
                if model.get("id") in (cfgmodel, cfgmodel.replace(":", "_")):
                    modalities = model.get("architecture", {}).get("input_modalities", [])
                    data["image_support"] = "image" in modalities
                    break

        except Exception as e:
            print("Failed to get model info! Image support disabled.\n"
                "Please note this is to be expected if you're not using llama-server!\n"
                "Set image_support in config manually.")
            traceback.print_exception(e)
    return data

image_support = False

globals().update(load_config(config, BOT_TOKEN))

# Enable/Disable Eval command for debugging. Probably safe to keep enabled if you own the bot.
enableEval = False

#Initialize shit
intents = discord.Intents.default()
intents.message_content = True
intents.messages = True
bot = commands.Bot(command_prefix=botPrefix, intents=intents)
tree = bot.tree
valve = False

typing_locks = {}

# ensure the folders exist
os.makedirs("data", exist_ok=True)

# bot events
@bot.event
async def on_ready():
    global valve
    global startup_time
    if not valve:
        await bot.tree.sync()
        valve = True
        startup_time = datetime.now().timestamp()

    print(f'{botName} Qup is ready (on {bot.user})')
    await bot.change_presence(activity=discord.CustomActivity(name=status))

@bot.event
async def on_message(message):
    if message.author.id == bot.user.id:
        return

    if message.content.lower().startswith("!ignore") or message.content.lower().endswith("!ignore"):
        return

    await bot.process_commands(message)
    if message.content.startswith(botPrefix):
        return

    if message.guild:
        aysmsquared = message.guild.id
    else:
        aysmsquared = message.channel.id

    db = load_db(aysmsquared)

    channel_id = message.channel.id
    db.setdefault("stm", {})
    db["stm"].setdefault(str(message.channel.id), [])
    if len(db["stm"][str(message.channel.id)]) > stmSize:
        db["stm"][str(message.channel.id)] = db["stm"][str(message.channel.id)][-stmSize:]
    stmcard = db["stm"][str(message.channel.id)]

    if len(stmcard) and type(stmcard[0]) is str:
        db["stm"][str(message.channel.id)] = []
        stmcard = db["stm"][str(message.channel.id)]

    db.setdefault("ltm", [])
    ltmcard = db["ltm"]

    is_bot_mentioned = bot.user in message.mentions
    should_respond = is_bot_mentioned or (channel_id in db.get("channels", []))

    if isinstance(message.channel, discord.channel.DMChannel):
        should_respond = True

    discardFreewill = False
    if not "freewill" in db:
        if message.author.bot:
            return
        db.setdefault("freewill", {"Enabled": freewillToggle, "msgFreq": freewillRespondChance, "reactFreq": freewillReactChance, "blocked_channels": [], "allowed_channels": []})
        discardFreewill = True
    freewillOn = db["freewill"]["Enabled"]

    if not should_respond and freewillOn:
        freewillsettings = db["freewill"]
        if message.channel.id in db["freewill"]["blocked_channels"]:
            return
        if db["freewill"]["allowed_channels"] and not message.channel.id in db["freewill"]["allowed_channels"]:
            return

        currentMsgChance = db["freewill"].get("msgFreq", freewillRespondChance)
        currentReactChance = db["freewill"].get("reactFreq", freewillReactChance)

        if not "WeighKeywords" in db["freewill"] or db["freewill"]["WeighKeywords"]:
            for word in message.content.split():
                if word.lower() in freewillKeywords and freewillKeywords[word.lower()] is not None:
                    currentMsgChance += float(freewillKeywords[word.lower()][0])
                    currentReactChance += float(freewillKeywords[word.lower()][1])

        currentMsgChance, currentReactChance = max(0, min(1, currentMsgChance)), max(0, min(1, currentReactChance))

        if random.random() < currentMsgChance:
            if message.author.bot:
                return
            if not nsfw_filter(message.content, noNSFW):
                return await message.channel.send("Sorry, but NSFW content isn't allowed")

            messagedata = message.content
            if not messagedata:
                messagedata = await unyap(message) # attempts to transcribe a voice message

            stmcard.append({"role": "user", "content": f'[{db.get("names", {}).get(str(message.author.id), None) or message.author.global_name or message.author.name}] {messagedata}'})

            if not message.channel.id in typing_locks:
                typing_locks[message.channel.id] = asyncio.Lock()

            async with typing_locks[message.channel.id]:
                async with message.channel.typing():
                    typing_locks[message.channel.id] = True
                    mem_resp, disc_resp = await get_bot_response(ltmcard, stmcard, None, message.channel)

                    try:
                        msg = await message.reply(disc_resp, allowed_mentions=discord.AllowedMentions.none())
                    except Exception:
                        try:
                            msg = await message.channel.send(disc_resp, allowed_mentions=discord.AllowedMentions.none())
                        except Exception:
                            msg = SimpleNamespace(id=None)
                            print(f"failed to send freewill message in #{message.channel.name} ({message.channel.id})")
                    stmcard.append({"role": "assistant", "content": mem_resp, "_discord_message_id": msg.id})
                    save_db(aysmsquared, db)
                    return

        if random.random() < currentReactChance:
            if message.author.bot:
                return
            if not nsfw_filter(message.content, noNSFW):
                return await message.channel.send("Sorry, but NSFW content isn't allowed")

            serv_pool = [str(emoji) for emoji in message.guild.emojis]

            query = (
                f"You are {botName}.\n"
                f"{mainPrompt}\n\n"
                f"Task: Choose exactly ONE emoji to react to the message.\n"
                f"Allowed Custom emojis: {serv_pool}\n"
                f"Do not explain your choice.\n"
                f"Do not output anything except the emoji."
                f"Only provide one emoji."
            )

            response = await query_openai(query, [{"role": "user", "content": message.content}])

            if response.strip():
                print(response)
                try:
                    await message.add_reaction(response)
                except Exception:
                    print(f"failed to add freewill react in #{message.channel.name} ({message.channel.id})")
            else:
                print("didn't react.")
            return

    if discardFreewill:
        db.pop('freewill', None)

    if not read_bot_messages:
        if message.author.bot:
            return

    if should_respond:
        if not nsfw_filter(message.content, noNSFW):
            return await message.channel.send("Sorry, but NSFW content isn't allowed")
        reply_block = ""
        ref = message.reference
        if ref is not None and ref.message_id:
            seen_ids = set()
            depth = 0
            reply_block = ""
            while ref and ref.message_id and depth < replyChainLimit:
                if ref.message_id in seen_ids:
                    break
                try:
                    replied_to = await message.channel.fetch_message(ref.message_id)
                except discord.NotFound:
                    break
                seen_ids.add(ref.message_id)
                if replied_to.author == bot.user:
                    reply_block = f"{botName}: {replied_to.content}\n" + reply_block
                else:
                    reply_block = f"{db.get("names", {}).get(str(replied_to.author.id), None) or replied_to.author.global_name or replied_to.author.name}: {replied_to.content}\n" + reply_block
                ref = replied_to.reference
                depth += 1

        messagedata = message.content
        if not messagedata:
            messagedata = await unyap(message) # attempts to transcribe a voice message

        stmcard.append({"role": "user", "content": f'[{db.get("names", {}).get(str(message.author.id), None) or message.author.global_name or message.author.name}] {messagedata}'})
        # Image processing
        imgs = []
        for attachment in message.attachments:
            if image_support and attachment.content_type and attachment.content_type.startswith("image/"): # make sure llm supports vision!!!
                try:
                    has_imgs = True
                    im = Image.open(io.BytesIO(await attachment.read()))
                    pn2 = io.BytesIO()

                    w, h = im.size
                    maxsize = 512
                    xsf = w / maxsize
                    ysf = h / maxsize
                    if xsf > ysf:
                        nw = maxsize
                        nh = int(h/xsf)
                    else:
                        nh = maxsize
                        nw = int(w/ysf)

                    if nw < w: # downscale if smaller
                        im = im.resize((nw,nh))
                    im = im.convert("RGB")
                    im.save(pn2, format='JPEG', quality=60)
                    imgs.append(base64.b64encode(pn2.getvalue()).decode("ascii"))
                except Exception as e:
                    print(f"image processing error: {e}")

        if imgs:
            ctx_old = stmcard[-1]["content"]
            stmcard[-1]["content"] = [{"type": "text", "text": ctx_old}]
            for img in imgs:
                stmcard[-1]["content"].append({"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,"+img}})

        if strict_memory:
            usr_msg = stmcard[-1]
        else:
            save_db(aysmsquared, db)

    if message.author.bot:
        return

    if should_respond:
        if not message.channel.id in typing_locks:
            typing_locks[message.channel.id] = asyncio.Lock()

        async with typing_locks[message.channel.id]:
            async with message.channel.typing():
                typing_locks[message.channel.id]

                mem_resp, disc_resp = await get_bot_response(ltmcard, stmcard, reply_block, message.channel)

                try:
                    msg = await message.reply(disc_resp, allowed_mentions=discord.AllowedMentions.none())
                except Exception:
                    try:
                        msg = await message.channel.send(disc_resp, allowed_mentions=discord.AllowedMentions.none())
                    except Exception:
                        msg = SimpleNamespace(id=None)
                        print(f"failed to send message in #{message.channel.name} ({message.channel.id})")

        db = load_db(aysmsquared) # reload db to reduce messages not existing because of race conditions
        stmcard = db["stm"][str(message.channel.id)]
        # Update STM
        if strict_memory:
            stmcard.append(usr_msg)
        stmcard.append({"role": "assistant", "content": mem_resp, "_discord_message_id": msg.id})
        save_db(aysmsquared, db)

async def get_bot_response(ltmcard, stmcard, reply_block = None, channel = None):
    # Load LTM
    ltm = ""
    for msg in ltmcard:
        ltm = ltm + f"{msg}\n"

    db = {}
    if channel:
        if channel.guild:
            aysmsquared = channel.guild.id
        else:
            aysmsquared = channel.id
        db = load_db(aysmsquared)

    # Random LTM summarization
    if random.random() < summarizeChance:
        await sleepe(await bot.get_context(message))

    instruct = db.get("instruct", {}).get(str(channel.id), None)
    if isinstance(channel, discord.TextChannel):
        channelname = channel.name

    # Prompt
    query = makeprompt(ltm, reply_block, instruct, channelname)

    # Model response
    response = await query_openai(query, stmcard)
    if not response.strip():
        response = errorMessage

    # normalize ts that pmo icl
    trimmed_response = re.sub(r"[\u200B\u00A0]", " ", response)

    if trimmed_response.startswith("["):
        trimmed_response = trimmed_response.split("]", 1)[1].strip()

    for sub in subs:
        trimmed_response = trimmed_response.replace(sub, subs[sub])

    cut_response = trimmed_response
    msg = SimpleNamespace(id=None)

    for emoj in emojis:
        cut_response = cut_response.replace(emoj, emojis[emoj])

    return trimmed_response, cut_response[:2000]

def makeprompt(ltm, reply_block = None, instruct = None, channelname = None):
    if reply_block:
        replyblock2 = f"the user is replying to these messages: {reply_block}\n"
    else:
        replyblock2 = ""

    if timezone:
        try:
            now = datetime.now(ZoneInfo(timezone))
            time_line = f"The current time is: {now}\n"
        except Exception as e:
            print(e)
    else:
        time_line = ""

    sampleconvers = ""
    if sampleConvo:
        sampleconvers = "here is an example of how you should respond:\n"
        sampleconvers += sampleConvo
    agnes = ""
    if age:
        agnes = f"age: {age} years old"

    instruct_block = ""
    if instruct:
        instruct_block = f"instructions for #{channelname or 'channel'}: {instruct}"

    query = (
    f"Name: {botName}\n"
    + f"{mainPrompt}\n"
    + f"{instruct_block}\n"
    + (f"knowledge: \n{knowledge}\n" if knowledge else "")
    + f"{agnes}"
    + (f"likes: {likes}\n" if likes else "")
    + (f"dislikes: {dislikes}\n" if dislikes else "")
    + (f"appearance: {appearance}.\n" if appearance else "")
    + (f"long-term memory:\n{ltm}\n" if ltm else "")
    + f"{time_line}\n"
    + (f"{responseSetup}\n" if responseSetup else "")
    + "Don't repeat yourself or rephrase previous messages.\n"
    + "Messages are prefixed with the sender's username in square brackets.\n"
    + (f"{sampleconvers}\n" if sampleconvers else "")
    + f"{replyblock2}"
    )
    return query

@bot.event
async def on_raw_reaction_add(payload):
    message = await bot.get_channel(payload.channel_id).fetch_message(payload.message_id)
    reaction = discord.utils.get(message.reactions, emoji="♻️")
    user = payload.member

    if not str(payload.emoji) == "♻️":
        return
    if not message.author.id == bot.user.id:
        return
    if message.content == "https://media.discordapp.net/attachments/1113681992593186878/1384914814161260667/3OjRd.gif":
        return

    aysmsquared = None
    if message.guild:
        aysmsquared = message.guild.id
    else:
        aysmsquared = message.channel.id

    db = load_db(aysmsquared)

    stm = db["stm"][str(payload.channel_id)]
    orig_id = None
    for i, msg in enumerate(stm):
        if msg.get('_discord_message_id') == message.id:
            orig_id = i

    if orig_id is not None:
        try:
            await message.edit(content="https://media.discordapp.net/attachments/1113681992593186878/1384914814161260667/3OjRd.gif")
        except Exception:
            print(f"failed to edit message in #{message.channel.name} ({message.channel.id})")

        db.setdefault("ltm", [])
        ltmcard = db["ltm"]

        mem_resp, disc_resp = await get_bot_response(ltmcard, stm[:orig_id], None, message.channel)

        try:
            await message.edit(content=disc_resp)
        except Exception as e:
            print(f"failed to edit message in #{message.channel.name} ({message.channel.id})\n{e}")

        db = load_db(aysmsquared) # reload db to reduce messages not existing because of race conditions
        stmcard = db["stm"][str(message.channel.id)]
        orig_id2 = None
        for i, msg in enumerate(stm):
            if msg.get('_discord_message_id') == message.id:
                orig_id2 = i
        if not orig_id2 is None:
            # Update STM
            stmcard[orig_id2] = {"role": "assistant", "content": mem_resp, "_discord_message_id": message.id}
            save_db(aysmsquared, db)
    else:
        print("edit message not found in stm.")

async def unyap(message: discord.Message): # this is an embedded version of the ncpol unyap
    tskt = speech_recognition.Recognizer()

    if not message.attachments:
        return None
    audio_attachments = [
        a for a in message.attachments
        if a.content_type and a.content_type.startswith("audio/")
    ]
    if not audio_attachments:
        return None

    attachment = audio_attachments[0]
    audio = await attachment.read()

    try:
        audio_file = io.BytesIO(audio)
        segment = AudioSegment.from_file(audio_file)
        wav_io = io.BytesIO()
        segment.export(wav_io, format="wav")
        wav_io.seek(0)

        with speech_recognition.AudioFile(wav_io) as source:
            audio_data = tskt.record(source)
            text = tskt.recognize_google(audio_data)
    except Exception:
        text = None

    return text

# command section
@bot.hybrid_command(help="enables automatic responses in channel")
async def activate(ctx):
    if ctx.guild and not ctx.author.guild_permissions.manage_channels and not ctx.author.guild_permissions.manage_guild:
        return await ctx.send("You do not have permission to activate the Qup (need manage channels or manage guild)", ephemeral=True)

    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    db.setdefault("channels", [])
    if ctx.channel.id not in db["channels"]:
        db["channels"].append(ctx.channel.id)
        save_db(ctx.guild.id, db)
        await ctx.send("Activated in this channel.")
    else:
        await ctx.send("I'm already active in this channel.")
    return

@bot.hybrid_command(help="disables automatic responses in channel")
async def deactivate(ctx):
    if not ctx.channel.permissions_for(ctx.guild.me).send_messages or not ctx.channel.permissions_for(ctx.guild.me).view_channel:
        return await ctx.send("I don't have permission to send or view messages in this channel.", ephemeral=True)

    if ctx.guild and not ctx.author.guild_permissions.manage_channels and not ctx.author.guild_permissions.manage_guild:
        return await ctx.send("You do not have permission to deactivate the Qup (need manage channels or manage guild)", ephemeral=True)

    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    db.setdefault("channels", [])

    if ctx.channel.id in db["channels"]:
        db["channels"].remove(ctx.channel.id)
        save_db(aysmsquared, db)
        await ctx.send("Deactivated in this channel.")
    else:
        await ctx.send("I'm not active in this channel.")
    return

@tree.command(name="freewill_rates", description="configure freewill response/reply chances")
@discord.app_commands.default_permissions(manage_guild=True)
async def freewill_rates(ctx: discord.Interaction, msgfreq: float = 0.03, reactfreq: float = 0.05, enabled: bool = True, weighkeywords: bool = True):
    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    db.setdefault("freewill", {})
    db["freewill"].update({
        "msgFreq" : msgfreq,
        "reactFreq" : reactfreq,
        "Enabled" : enabled,
        "WeighKeywords" : weighkeywords,
    })


    messg = f"Freewill mode set to: {int(msgfreq*100)}% Reply Chance, {int(reactfreq*100)}% React Chance"
    if weighkeywords:
        messg = messg + " with weighed keywords"
    else:
        messg = messg + " without weighed keywords"

    if not enabled:
        messg = f"Freewill mode set to: Off."

    try:
        await ctx.response.send_message(messg)
    except Exception:
        await ctx.channel.send(messg)

    save_db(aysmsquared, db)
    return
@tree.command(name="freewill_blacklist", description="block freewill in channels")
@discord.app_commands.default_permissions(manage_guild=True)
async def freewill_rates(ctx: discord.Interaction, channel: discord.TextChannel = None):
    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)
    db.setdefault("freewill", {})
    db["freewill"].setdefault("blocked_channels", [])

    if channel is None:
        out = f"Blacklisted Channels: {', '.join([f'<#{channelid}>' for channelid in db['freewill']['blocked_channels']])}"
    elif not channel.id in db["freewill"]["blocked_channels"]:
        out = f"Added channel {channel.mention} to Blacklist"
        db["freewill"]["blocked_channels"].append(channel.id)
        save_db(aysmsquared, db)
    else:
        out = f"Removed channel {channel.mention} from Blacklist"
        db["freewill"]["blocked_channels"].remove(channel.id)
        save_db(aysmsquared, db)

    try:
        await ctx.response.send_message(out)
    except Exception:
        await ctx.channel.send(out)
@tree.command(name="freewill_whitelist", description="only allow freewill in certain channels")
@discord.app_commands.default_permissions(manage_guild=True)
async def freewill_rates(ctx: discord.Interaction, channel: discord.TextChannel = None):
    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)
    db.setdefault("freewill", {})
    db["freewill"].setdefault("allowed_channels", [])

    if channel is None:
        out = f"Whitelisted Channels: {', '.join([f'<#{channelid}>' for channelid in db['freewill']['allowed_channels']])}"
    elif not channel.id in db["freewill"]["allowed_channels"]:
        out = f"Added channel {channel.mention} to Whitelist"
        db["freewill"]["allowed_channels"].append(channel.id)
        save_db(aysmsquared, db)
    else:
        out = f"Removed channel {channel.mention} from Whitelist"
        db["freewill"]["allowed_channels"].remove(channel.id)
        save_db(aysmsquared, db)

    try:
        await ctx.response.send_message(out)
    except Exception:
        await ctx.channel.send(out)

@bot.hybrid_command(help="clears stm in channel")
@app_commands.user_install()
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def wack(ctx):
    if wackPermCheck and isinstance(ctx.channel, discord.TextChannel) and not ctx.author.guild_permissions.manage_channels and not ctx.author.guild_permissions.manage_guild and not str(ctx.author.id) in ownerIds:
        return await ctx.send("You do not have permission to clear memory", ephemeral=True)

    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    db.setdefault("stm", {})
    db["stm"].setdefault(str(ctx.channel.id), [])

    if len(db["stm"][str(ctx.channel.id)]) != 0:
        db["stm"][str(ctx.channel.id)] = []
        try:
            await ctx.send(wackmsg)
        except Exception:
            await ctx.channel.send(wackmsg)
        save_db(aysmsquared, db)
    else:
        await ctx.send((wackmsg + "\n-# STM was empty")[:2000])
        return

@bot.hybrid_command(help="generates long term memory for your qup")
async def sleep(ctx):
    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    db.setdefault("stm", {})
    db["stm"].setdefault(str(ctx.channel.id), [])
    stmcard = db["stm"][str(ctx.channel.id)]

    try:
        await ctx.send("...")
    except Exception:
        await ctx.channel.send("...")

    prompt = (
        f"Here's some information. {knowledge}. Don't summerize things from here, it's only here for clarification."
        f"Summarize the following conversation into a brief long-term memory suitable for character memory, "
        f"keeping it under 2000 characters. do NOT say things like \"Here's a summary of the conversation\", just give the plain summary, with no extra fluff"
    )
    if stmcard:
        summary = await query_openai(prompt, stmcard)
        summary = summary[:1999]

        db.setdefault("ltm", [])
        db["ltm"].append(summary)
        save_db(aysmsquared, db)

    try:
        await ctx.send(sleepmsg)
    except Exception:
        await ctx.channel.send(sleepmsg)
    return

# messageless version for summerization
async def sleepe(ctx):
    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    db.setdefault("stm", {})
    db["stm"].setdefault(str(ctx.channel.id), [])
    stmcard = db["stm"][str(ctx.channel.id)]

    prompt = (
        f"Here's some information. {knowledge} Don't summerize things from here, it's only here for clarification."
        f"Summarize the following conversation into a brief long-term memory suitable for character memory, "
        f"keeping it under 2000 characters. do NOT say things like \"Here's a summary of the conversation\", just give the plain summary, with no extra fluff"
    )
    if not stmcard:
        return

    summary = await query_openai(prompt, stmcard)
    summary = summary[:1999]

    db.setdefault("ltm", [])
    db["ltm"].append(summary)
    save_db(aysmsquared, db)

    return

@bot.hybrid_command(help="deletes all data in server")
async def wipe(ctx):
    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    if ctx.guild and not ctx.author.guild_permissions.manage_channels and not ctx.author.guild_permissions.manage_guild and not str(ctx.author.id) in ownerIds:
        return await ctx.send("You do not have permission to clear memory", ephemeral=True)

    removed = len(db["stm"])

    db.pop("stm", None)
    db.pop("ltm", None)

    await ctx.send(f"Cleared {removed} STM channels and deleted long term memory.")
    save_db(aysmsquared, db)
    return

@bot.hybrid_command(help="(owner only) reloads config")
async def reload(ctx):
    if not str(ctx.author.id) in ownerIds:
        return await ctx.send("You do not have permission to reload config", ephemeral=True)

    with open("config.json", "r") as f:
        config = json.load(f)

    globals().update(load_config(config, BOT_TOKEN))
    bot.command_prefix = botPrefix

    print("Configuration has been reloaded!")
    await ctx.send("Reloaded Config!")
    await bot.change_presence(activity=discord.CustomActivity(name=status))
    return

@bot.hybrid_command(help="tell the Qup what to call you (blank to reset)")
async def name(ctx, *, name: str = None):
    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)
    db.setdefault("names", {})
    if name:
        db["names"][str(ctx.author.id)] = name
        res = f"I'll call you {name} now"
    else:
        oldname = db["names"].pop(str(ctx.author.id), None)
        res = f"I'll no longer call you {oldname} now"

    save_db(ctx.guild.id, db)

    await ctx.send(res)
    return

@bot.hybrid_command(help="give the Qup per-channel instructions (blank to reset)")
async def instruct(ctx, *, instruction: str = None):
    if ctx.guild and not ctx.author.guild_permissions.manage_channels and not ctx.author.guild_permissions.manage_guild and not str(ctx.author.id) in ownerIds:
        return await ctx.send("You do not have permission to set instructions", ephemeral=True)

    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)
    db.setdefault("instruct", {})
    if instruction:
        db["instruct"][str(ctx.channel.id)] = instruction
        res = f"Instructions for channel: {instruction}"
    else:
        db["instruct"].pop(str(ctx.channel.id), None)
        res = f"Removed instructions for channel"

    save_db(ctx.guild.id, db)

    await ctx.send(res)
    return

@bot.hybrid_command(help="view and manage the Qup's long term memories")
@app_commands.describe(query="leave blank for list, input index to delete, or string to append thing to ltm")
async def ltm(ctx, *, query: str = ""):
    if query and ctx.guild and not ctx.author.guild_permissions.manage_channels and not ctx.author.guild_permissions.manage_guild and not str(ctx.author.id) in ownerIds:
        return await ctx.send("You do not have permission to edit memories", ephemeral=True)

    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)
    db.setdefault("ltm", [])

    if query.isdigit():
        if len(db["ltm"]) <= int(query):
            res = "invalid index"
        else:
            removed = db["ltm"].pop(int(query))
            res = f"deleted memory `{removed}`"
            save_db(ctx.guild.id, db)
    elif query:
        db["ltm"].append(query)
        res = f"inserted memory: {query}"
        save_db(ctx.guild.id, db)
    else:
        i = 0
        memlist = ""
        for mem in db["ltm"]:
            memlist += f"{i}. {mem}\n"
            i+=1
        res = "```\nList of Memories:\n"+memlist+"```"

    await ctx.send(res[:2000])
    return

def relativetime(time: float):
    time = round(time)
    days = time//86400
    hours = (time%86400)//3600
    minutes = (time%3600)//60
    seconds = (time%60)
    ts = ''
    if days:
        ts+=f"{days}d, "
    if hours:
        ts+=f"{hours}h "
    if minutes:
        ts+=f"{minutes}m "
    if seconds:
        ts+=f"{seconds}s"
    return ts

@bot.hybrid_command(help="shows bot info")
async def about(ctx):
    s = "s are" if len(ownerIds) > 1 else " is"
    img = " 🖼️" if image_support else ""
    embed = discord.Embed(
        title="💕🍵✨ QuteTea AI",
        description=f"""**QuteTea AI** is a self-hostable Discord AI Chatbot.
        **[Github Repo](https://github.com/Maristocratic-Communications/QT-AI)**

        This Qup's owner{s} {', '.join([f'**<@{ownerid}>**' for ownerid in ownerIds])}
        In **{len(bot.guilds)}** servers
        Awake for **{relativetime(datetime.now().timestamp() - startup_time or 0).strip()}**
        This Qup's AI model is **`{Model}`{img}**"""
        ,
        color=discord.Color.pink()
    )
    embed.set_footer(text="QuteTea AI v1.6 by @mari.avif")
    await ctx.send(embed=embed)
    return

@bot.command(help="complex eval, multi-line + async support")
async def eval(ctx, *, prompt: str):
    if str(ctx.author.id) == ownerId and enableEval:
        # complex eval, multi-line + async support
        # requires the full `await message.channel.send(2+3)` to get the result
        # Command from Cat Bot, adapted to Discord.py text command format
        spaced = ""
        for i in prompt.split("\n"):
            spaced += "  " + i + "\n"

        intro = (
            "async def go(prompt, bot, ctx):\n"
            " try:\n"
        )
        ending = (
            "\n except Exception:\n"
            "  await ctx.send(traceback.format_exc())"
            "\nbot.loop.create_task(go(prompt, bot, ctx))"
        )

        complete = intro + spaced + ending
        exec(complete)

@bot.hybrid_command(help="restarts the Qup")
async def restart(ctx):
    if str(ctx.author.id) in ownerIds:
        print("restart has been triggered...")
        await ctx.send("restarting bot...")
        os.execv(sys.executable, ['python'] + sys.argv)
    else:
        await ctx.send("You can't do that, you're not the owner")

@tree.command(name="ask", description="ask the Qup something")
@app_commands.user_install()
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def ask_cmd(ctx: discord.Interaction, prompt: str):
    await ctx.response.defer()

    aysmsquared = None
    if ctx.guild:
        aysmsquared = ctx.guild.id
    else:
        aysmsquared = ctx.channel.id

    db = load_db(aysmsquared)

    db.setdefault("stm", {})
    db["stm"].setdefault(str(ctx.channel.id), [])

    if len(db["stm"][str(ctx.channel.id)]) > stmSize:
        db["stm"][str(ctx.channel.id)] = db["stm"][str(ctx.channel.id)][-stmSize:]
    stmcard = db["stm"][str(ctx.channel.id)]
    if len(stmcard) and type(stmcard[0]) is str:
        db["stm"][str(ctx.channel.id)] = []
        stmcard = db["stm"][str(ctx.channel.id)]

    db.setdefault("ltm", [])
    ltmcard = db["ltm"]

    stmcard.append({"role": "user", "content": f'[{db.get("names", {}).get(str(ctx.author.id), None) or ctx.user.global_name or ctx.user.name}] {prompt}'})

    mem_resp, disc_resp = await get_bot_response(ltmcard, stmcard)

    try:
        msg = await ctx.followup.send(disc_resp, allowed_mentions=discord.AllowedMentions.none())
    except Exception:
        msg = SimpleNamespace(id=None)
        print(f"failed to send /ask message in {ctx.channel.id}")
    stmcard.append({"role": "assistant", "content": mem_resp, "_discord_message_id": msg.id})
    save_db(aysmsquared, db)

@tree.command(name="source", description="get bot's source code")
@app_commands.user_install()
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def source_cmd(ctx: discord.Interaction):
    await ctx.response.defer()
    await ctx.followup.send(file=discord.File(__file__))

# end section because i think i eat sand sometimes

async def query_openai(prompt, history: list = []): # include the query
    try:
        url = modelURL
        modl = Model if ollama else Model.replace(":", "_") # wrap Ollama-style names to OpenAI/llama-serve
        data = {
            "model": modl,
            "messages": [{"role": "system", "content": prompt}, *history],
            "stream": True,
            "reasoning_effort": reasoning_effort,
            "temperature": temperature,
            "frequency_penalty": repeatPenalty - 1.0,
            "top_k": top_k,
            "top_p": top_p,
            "max_tokens": 16384
        }

        headers = {"Authorization": f"Bearer {API_KEY}"} if API_KEY else {}

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data, headers=headers) as resp:
                if resp.status != 200:
                    return f"Error: {resp.status}, {await resp.text()}"

                full_response = ""
                async for line in resp.content:
                    if line:
                        line = line.decode().strip()

                        if line.startswith("data: "):
                            chunk = line[6:]

                            if chunk == "[DONE]":
                                break

                            try:
                                json_chunk = json.loads(chunk)
                                full_response += (
                                    json_chunk.get("choices", [{}])[0]
                                    .get("delta", {})
                                    .get("content", "") or ""
                                )
                            except json.JSONDecodeError:
                                pass

                if "exceed_context_size_error" in full_response and full_response.startswith('"Error: 400, '):
                    full_response = toolongmsg
                return full_response

    except Exception as e:
        print(e)
        return errorMessage

def load_db(serverId):
    if not os.path.exists(f"data/{serverId}.json"):
        return {}
    with open(f"data/{serverId}.json", "r") as f:
        try:
            return json.load(f)
        except Exception as e:
            print(f"broken database or other loading error! {e}")
            return {}

def save_db(serverId, db):
    path = f"data/{serverId}.json"
    temp = path + ".tmp"

    with open(temp, "w") as f:
        json.dump(db, f, indent=2)

    os.replace(temp, path)

def nsfw_filter(inputted: str, noNSFW: bool = True):
    if not noNSFW:
        return True

    nsfw_b64 = b'c2V4LG51ZGUsbmFrZWQscG9ybixib29icyxicmVhc3RzLGNvY2ssZGljayxwZW5pcyx2YWdpbmEsYW5hbCxzM3gsY3VtLG9yZ2FzbSxjbGl0LHNwZXJtLGpvcmssZ29vbixkb25nLGZhcCxwdXNzeSxjb29jaGllLGNvb2NoLHZhamF5amF5LHRpdHMsbmlwcGxlcyxhcmVvbGEsbWlsZixkaWxmLGJkc20sZmV0aXNoLGRlZXB0aHJvYXQsaGFuZGpvYixibG93am9iLHJpbWpvYixkb2dneXN0eWxlLHRocmVlc29tZSxmb3Vyc29tZSxnYW5nYmFuZyxjcmVhbXBpZSxjdW1zaG90LGJ1a2tha2Usc3BpdHJvYXN0LHNpeHR5bmluZSxqZXJraW5nLG1hc3R1cmJhdGUsbWFzdHVyYmF0aW9uLGplcmsgb2ZmLGRpbGRvLGJ1dHRwbHVnLHZpYnJhdG9yLHN0cmFwb24scGVnZ2luZyxmbGVzaGxpZ2h0LG1vYW4sdm9yZSxvbmx5ZmFucyxjYW1naXJsLGNhbWd1eSxjYW13aG9yZSxoZW50YWkscnVsZTM0LHJhcGU='

    nsfw_words = b64decode(nsfw_b64).decode('ascii')

    nsfw_keywords = nsfw_words.split(",")

    for keyword in nsfw_keywords:
        if f" {keyword}" in inputted.lower() or inputted.startswith(keyword):
            return False

    return True

bot.run(BOT_TOKEN)
