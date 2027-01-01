# QuteTea AI
Self-Hostable AI Chatbot for Discord

## Setup Instructions

Step 0. Make sure an OpenAI-compatible API (llama-server preferred) is set up, running, and working.

I believe most cloud providers with standard OpenAI authentication should work (minus modality detection, which is llama-server specific and has a manual config fallback), but it is not tested. ollama and llama-server are known working.

Step 1. Set up and Enable the Python Venv. The start.sh and start.bat expect the venv to be in python-venv, so run `python -m venv ./python-venv/` to create the venv

Step 2. run `pip install discord.py aiohttp python-dotenv tzdata SpeechRecognition pydub requests Pillow` to get needed packages. You will need to enable the venv doing this. This is shown in start.sh and start.bat for Windows and *nix systems

Step 3. `pydub` requires ffmpeg. Make sure ffmpeg is installed and operable.

Step 4. create a .env file containing `BOT_TOKEN=[Insert Token here, without brackets]`

Step 5. Edit config.json to configure your custom AI bot.

Step 6. Run the bot using start.sh or start.bat

## Config Guide
(This is for demonstration and is not valid JSON)
```js
{
    "botName": "QuteTea AI Qup", // name of the QuteTea AI bot
    "modelURL": "http://127.0.0.1:9931/v1/chat/completions", // API for model inference
    "Model": "llama3.2:latest", // AI Model. Ollama syntax is used here. The name is translated to llama-server automatically unless ollama is flagged true.
    "status": "use {botPrefix}help", // The bot's discord status
    "mainPrompt": "You are a Template bot for QuteTea AI with a default config. Your name is set to {bot_name}.", // Main Qup prompt. this is where you describe the character and stuff
    "knowledge": [], // general knowledge. you can put misc facts into this field
    "likes": "", // things the Qup likes
    "dislikes": "", // things the Qup does not like
    "appearance": "", // how the Qup should look
    "responseSetup": "", // How the Qup should respond
    "sampleConvo": "", // A sample conversation for the Qup to follow along with
    "age": "", // The age of the Qup (in years).
    "errorMessage": "{bot_name} has encountered an error. please say that again", // Message to raise on generation errors
    "stmSize": 50, // amount of messages the Qup's STM can hold
    "timezone": false, // if set to a timezone string, it tells the Qup the current time in X timezone.
                       // Timezone example: "America/New_York"
    "noNSFW": true, // enables/disables the NSFW filter
    "summarizeChance": 0.02, // the chance (0.0 to 1.0), on each message, for the Qup to generate a LTM memory
    "freewillToggle": false, // enables/disables the Qup's Freewill. Servers can override this.
    "freewillReactChance": 0.05, // chance for the Qup to add a reaction for Freewill
    "freewillRespondChance": 0.03, // chance for the Qup to respond for Freewill. This takes precedence over Reactions
    "freewillKeywords": {}, // A list of keywords the bot adds to the chances when present. additive.
                            // Each entry is a list that's keyed with a keyword, and contains a list with 2 floats.
                            // first is the response chance modifier, and the second is the reaction chance modifier.
    "replyChainLimit": 5, // amount of replies in a chain the bot will reference
    "temperature": 0.7, // AI Generation temperature. Lower is more deterministic, higher is more creative and random
    "repeatPenalty": 1.2, // AI Generation repeat penalty. <1 rewards the bot for reusing tokens, >1 punishes it for doing so.
    "wackmsg": "Short term memory cleared.", // Message to use when /wack is ran (the STM is cleared)
    "sleepmsg": "Long term memory saved.", // Message to send when /sleep is ran (an entry is added to the LTM)
    "toolongmsg": "This conversation has gotten too long. Please start a new one.". // Message to send when the context menu is full
    "top_k": 50, // AI Generation top_k
    "top_p": 0.9, // AI Generation top_p
    "emojis": {}, // Bot's "emojis", which are strings replaced by other strings in the frontend. Can help finicky models to get discord emojis right or not fail on emoticons
                  // format: {"<source>": "<:output:emoji-id>"}
    "subs": {}, // These are the same as emojis but also edit the STM entry in the backend
    "ollama": false, // if True, disables the Ollama-to-standard model name translation
    "image_support": null, // If True, assumes model supports vision. If False, assumes it does not. If null, it probes the llama-server API to see if it is supported. This is not guaranteed to be supported on other OpenAI-compatible APIs!
    "strict_memory": false, // If True, it prevents STM entries from user messages to be written before a bot's response is. Also prevents bot messages from being read as a side effect.
    "read_bot_messages": true, // If False, bot messages are ignored and not added to the STM
    "wackPermCheck": true, // If True, it executes a permission check on the user invoking /wack. If false, it does not
    "reasoning_effort": "none", // Sets the LLM's reasoning effort. recommended values for QuteTea AI are "none" and "low".
    "multiple_messages": false, // If true, the bot can send multiple messages for a single response. Splits on double Linebreaks.
    "image_format": 'JPEG', // STM image format
    "image_quality": 60, // STM image quality
    "image_max_size": 512, // STM max stored image dimensions. downscaled internally without stretching
    "resp_timeout": 120 // max time, in seconds, the bot will wait for an API response
}
```

## Licensing
QT-AI v1.0 to v1.4 are provided under the MCNCSL 1.1 ONLY. QT-AI v1.5 and onward are provided under either the MCNCSL 1.1 or the AGPL 3.0, at the user's discretion.
