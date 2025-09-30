import discord
from discord.ext import commands
import yt_dlp
import os
import asyncio
from dotenv import load_dotenv
import multiprocessing

load_dotenv()


TOKENS = [
    os.getenv('DISCORD_TOKEN_1'),
    os.getenv('DISCORD_TOKEN_2'),
    os.getenv('DISCORD_TOKEN_3'),
    os.getenv('DISCORD_TOKEN_4'),
    os.getenv('DISCORD_TOKEN_5'),
    os.getenv('DISCORD_TOKEN_6')
]


VOICE_CHANNEL_IDS = [
    1311282768847704064,  # للبوت 1
    1311282768847704064,  # للبوت 2
    1311282768847704064,  # للبوت 3
    1311282768847704064,  # للبوت 4
    1311282768847704064,  # للبوت 5
    1311282768847704064   # للبوت 6
]

def run_bot(token, voice_channel_id, bot_number):
    """دالة لتشغيل نسخة من البوت"""
    
    intents = discord.Intents.default()
    intents.message_content = True
    intents.voice_states = True  

    bot = commands.Bot(command_prefix=f'{bot_number}', intents=intents)  # بادئة مختلفة لكل بوت

    silent_audio_file = "silence.mp3"      

    @bot.event
    async def on_ready():
        print(f'✅ البوت {bot_number} ({bot.user.name}) جاهز للتشغيل!')

        channel = bot.get_channel(voice_channel_id)
        if channel and isinstance(channel, discord.VoiceChannel):
            if not discord.utils.get(bot.voice_clients, guild=channel.guild):
                try:
                    vc = await channel.connect()
                    vc.play(discord.FFmpegPCMAudio(silent_audio_file))
                    print(f"🎧 البوت {bot_number} انضم إلى قناة الصوت وتشغيل الصوت الصامت.")
                except Exception as e:
                    print(f"❌ حدث خطأ أثناء الاتصال بقناة الصوت للبوت {bot_number}: {e}")
            else:
                print(f"⚠️ البوت {bot_number} موجود فعلاً في القناة.")
        else:
            print(f"❌ حدث خطأ أثناء الاتصال بقناة الصوت للبوت {bot_number}.")

    @bot.event
    async def on_voice_state_update(member, before, after):
        if member.id != bot.user.id:
            return

        channel = bot.get_channel(voice_channel_id)

        if before.channel and after.channel is None:
            print(f"⚠️ البوت {bot_number} تم فصله. جاري إعادة الاتصال...")
            await asyncio.sleep(1)
            try:
                vc = await channel.connect()
                vc.play(discord.FFmpegPCMAudio(silent_audio_file))
                print(f"✅ البوت {bot_number} أعيد الاتصال.")
            except Exception as e:
                print(f"❌ فشل إعادة الاتصال للبوت {bot_number}: {e}")

        elif after.channel and after.channel.id != voice_channel_id:
            print(f"⚠️ البوت {bot_number} تم نقله إلى {after.channel.name}. جاري العودة للقناة الرئيسية...")
            await asyncio.sleep(1)
            try:
                if member.guild.voice_client:
                    await member.guild.voice_client.disconnect()
                vc = await channel.connect()
                vc.play(discord.FFmpegPCMAudio(silent_audio_file))
                print(f"✅ البوت {bot_number} عاد إلى القناة الرئيسية.")
            except Exception as e:
                print(f"❌ فشل العودة للقناة الرئيسية للبوت {bot_number}: {e}")

    @bot.command(name='join')
    async def join(ctx):
        if not ctx.author.voice:
            await ctx.send("❌ أنت لست في قناة صوتية.")
            return
        vc = await ctx.author.voice.channel.connect()
        vc.play(discord.FFmpegPCMAudio(silent_audio_file))
        await ctx.send("✅ تم الانضمام وتشغيل الصوت الصامت.")

    @bot.command(name='leave')
    async def leave(ctx):
        vc = ctx.voice_client
        if vc and vc.is_connected():
            await vc.disconnect()
            await ctx.send("👋 غادر قناة الصوت.")
        else:
            await ctx.send("❌ لست متصل بقناة صوتية.")

    @bot.command(name='play')
    async def play(ctx, *, query):
        if not ctx.author.voice:
            await ctx.send("❌ يجب أن تكون في قناة صوتية لاستخدام هذا الأمر.")
            return

        vc = ctx.voice_client
        if not vc:
            await ctx.invoke(join)
            vc = ctx.voice_client

        if ctx.author.voice.channel != vc.channel:
            await ctx.send("⚠️ يجب أن تكون في نفس قناة الصوت مثل البوت.")
            return

        if vc.is_playing():
            vc.stop()

        ydl_opts = {
            'format': 'bestaudio[ext=webm][acodec=opus]/bestaudio',
            'quiet': True,
            'default_search': 'ytsearch',
            'noplaylist': True
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(query, download=False)
                if 'entries' in info:
                    info = info['entries'][0]
                audio_url = info['url']
                title = info.get('title', 'Unknown Title')
        except Exception as e:
            await ctx.send(f"❌ حدث خطأ في جلب الصوت: `{e}`")
            return

        def after_playing(error):
            if error:
                print(f"Error playing audio: {error}")
            if vc and not vc.is_playing():
                vc.play(discord.FFmpegPCMAudio(silent_audio_file))

        try:
            source = discord.FFmpegPCMAudio(
                audio_url,
                before_options='-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
                options='-vn'
            )
            vc.play(source, after=after_playing)
            await ctx.send(f"🎶 الآن يشغل: **{title}**")
        except Exception as e:
            await ctx.send(f"❌ حدث خطأ: `{e}`")

    @bot.command(name='pause')
    async def pause(ctx):
        if ctx.voice_client and ctx.voice_client.is_playing():
            ctx.voice_client.pause()
            await ctx.send("⏸️ إيقاف مؤقت.")
        else:
            await ctx.send("❌ لا يوجد شيء مشغّل حالياً.")

    @bot.command(name='resume')
    async def resume(ctx):
        if ctx.voice_client and ctx.voice_client.is_paused():
            ctx.voice_client.resume()
            await ctx.send("▶️ استئناف التشغيل.")
        else:
            await ctx.send("❌ لا يوجد شيء متوقف مؤقتاً.")

    @bot.command(name='stop')
    async def stop(ctx):
        vc = ctx.voice_client
        if vc and vc.is_playing():
            vc.stop()
            vc.play(discord.FFmpegPCMAudio(silent_audio_file))
            await ctx.send("⏹️ توقف. العودة للصوت الصامت.")
        else:
            await ctx.send("❌ لا يوجد شيء مشغّل حالياً.")


    bot.run(token)

if __name__ == '__main__':
    processes = []
    
    for i, (token, channel_id) in enumerate(zip(TOKENS, VOICE_CHANNEL_IDS), 1):
        if token and token != "TOKEN":
            p = multiprocessing.Process(target=run_bot, args=(token, channel_id, i))
            p.start()
            processes.append(p)
            print(f"🚀 بدء تشغيل البوت رقم {i}")
        else:
            print(f"⚠️ توكن البوت رقم {i} غير موجود أو غير صالح")


    for p in processes:
        p.join()