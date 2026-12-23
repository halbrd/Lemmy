import sys
sys.path.append('..')
from module import Module

import discord
import datetime

CACHE_LOC = 'cache/Info/'

class Info(Module):
    docs = {
        'description': 'Provides information about Discord entities'
    }

    docs_server_info = {
        'description': 'Provides information about the current server'
    }
    async def cmd_server_info(self, message, args, kwargs):
        server = message.channel.guild
        embed = discord.Embed()

        # name, icon
        embed.set_author(name=server.name, icon_url=server.icon.url if server.icon else None)
        # member count and server size
        embed.add_field(name=f'{server.member_count} members', value='Large-sized server' if server.large else 'Standard-sized server', inline=True)
        # roles
        role_counts = {}
        for member in server.members:
            for role in member.roles:
                role_counts[role.name] = role_counts.get(role.name, 0) + 1
        sorted_roles = sorted(role_counts, key=role_counts.get, reverse=True)
        embed.add_field(name=f'{len(server.roles)} roles', value=f'Top roles: {", ".join(sorted_roles[1:min([4, len(sorted_roles)])])}', inline=True)
        # emojis
        embed.add_field(name=f'{len(server.emojis)} emojis',
          value=f'{len(list(filter(lambda emoji: not emoji.animated, server.emojis)))} static, {len(list(filter(lambda emoji: emoji.animated, server.emojis)))} animated', inline=True)
        # afk voice channel
        if server.afk_channel:
            embed.add_field(name='AFK voice channel', value=f'{server.afk_channel.name} ({server.afk_timeout // 60} mins)', inline=True)
        # system channel
        if server.system_channel:
            embed.add_field(name='System channel', value='#' + server.system_channel.name, inline=True)
        # verification/mfa level
        # note: the __str__ call on the following line is NOT redundant, due to how the enum resolves
        embed.add_field(name=f'Verification level: {str(server.verification_level)}', value=f'MFA {"not " if server.mfa_level == 0 else ""}required', inline=True)
        # content filter
        embed.add_field(name=f'Content filter', value=server.explicit_content_filter, inline=True)
        # owner
        embed.add_field(name=f'Current owner', value=f'@{server.owner.nick or server.owner.name}', inline=True)
        # splash
        if server.splash:
            embed.add_field(name=f'Splash', value=server.splash.url, inline=True)
        # special features
        if server.features:
            embed.add_field(name='Special Features', value=server.features, inline=True)
        # server icon
        if server.icon:
            embed.set_image(url=server.icon.url)
        # creator
        embed.set_footer(text=f'Created by @{server.owner.nick or server.owner.name}', icon_url=server.owner.display_avatar.url)
        # created at
        embed.timestamp = server.created_at

        await message.channel.send(embed=embed)

    def resolve_member(server, term):
        try_attrs = [ 'id', 'mention', 'nick', 'name' ]

        for attr in try_attrs:
            user = discord.utils.find(lambda user: str(getattr(user, attr)).lower() == term.lower(), server.members)
            if user:
                return user

        return None

    docs_user_info = {
        'description': 'Provides information about a user',
        'usage': 'user_info <id, username, or mention>',
        'examples': [
            'user_info 174046218190716929',
            'user_info Lemmy',
            'user_info @Lemmy'
        ]
    }
    async def cmd_user_info(self, message, args, kwargs):
        if len(args) > 1:
            await self.send_error(message)
            return

        if len(args) == 0:  # author provided no args - inspect author
            user = message.author
        elif len(message.mentions) > 0:  # author mentioned a user - inspect that member
            user = message.mentions[0]
        else:  # author typed something else - let's figure out what it is
            search_term = args[0]
            user = Info.resolve_member(message.guild, search_term)

            if not user:
                await self.send_error(message, comment=f'Couldn\'t find a user that matched \'{search_term}\'')
                return

        embed = discord.Embed()

        # username, discriminator, nickname, default avatar
        embed.set_author(name=user.name + (f'#{user.discriminator}' if user.discriminator != '0' else '') + (f' ({user.nick})' if user.nick else '') + (' [🤖]' if user.bot else ''), icon_url=user.default_avatar.url)
        # online status
        status_colors = {
            'online': discord.Color.green(),
            'idle': discord.Color.gold(),
            'dnd': discord.Color.red(),
            'offline': discord.Color.light_grey()
        }
        if str(user.status) in status_colors:
            embed.color = status_colors[str(user.status)]
        # top role
        embed.add_field(name='Top role', value=user.top_role.name)
        # joined server at
        joined_at_aest = user.joined_at.replace(tzinfo=datetime.timezone.utc).astimezone(tz=None)
        embed.add_field(name=f'Joined {message.guild.name}', value=f'{joined_at_aest:%B %d, %Y - %H:%M}')

        # voice state
        if user.voice:
            state = ''
            # the order of these is semi-important
            if user.voice.self_mute:
                state = 'self muted'
            if user.voice.self_deaf:
                state = 'self deafened'
            if user.voice.mute:
                state = 'server muted'
            if user.voice.deaf:
                state = 'server deafened'
            if user.voice.afk:
                state = 'afk'
            if state == '':
                state = 'talking'
            embed.add_field(name=f'Currently {state}', value=user.voice.channel.name, inline=True)

        # avatar
        embed.set_image(url=(user.avatar or user.default_avatar).url)
        # joined Discord at
        embed.set_footer(text=f'Joined Discord:')
        embed.timestamp = user.created_at

        embeds = [embed]
        # server-specific avatar
        if user.guild_avatar:
            embed2 = discord.Embed()
            embed2.set_image(url=user.guild_avatar.url)
            embed2.add_field(name=f'{message.channel.guild.name} avatar', value='')
            embeds.append(embed2)

        await message.channel.send(embeds=embeds)

    def resolve_channel(server, term):
        try_attrs = [ 'id', 'mention', 'name' ]

        for attr in try_attrs:
            channel = discord.utils.find(lambda channel: str(getattr(channel, attr)).lower() == term.lower(), server.channels)
            if channel:
                return channel

        return None

    docs_channel_info = {
        'description': 'Provides information about a channel',
        'usage': 'channel_info <id, name, or mention>',
        'examples': [
            'channel_info 110624691177177088',
            'channel_info tech',
            'channel_info #tech'
        ]
    }
    async def cmd_channel_info(self, message, args, kwargs):
        if len(args) > 1:
            await self.send_error(message)
            return

        if len(args) == 0:
            channel = message.channel
        elif len(args) == 1:
            search_term = args[0]
            channel = Info.resolve_channel(message.guild, search_term)

            if not channel:
                await self.send_error(message, comment=f'Couldn\'t find a channel that matched \'{search_term}\'')
                return

        embed = discord.Embed()

        if type(channel) == discord.TextChannel:
            # name, icon
            embed.set_author(name='#' + channel.name, icon_url='https://cdn.discordapp.com/attachments/166125798611353600/1098791449400705097/zcaLaDF.png')
            # slow mode delay
            embed.add_field(name='Slow mode delay', value=f'{channel.slowmode_delay} seconds', inline=True)
            # recent messages
            messages_in_last_month = 0
            messages_in_last_day = 0
            hourglass_added = False

            async for _message in channel.history(limit=None, after=datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=28)):
                messages_in_last_month += 1

                if _message.created_at > datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1):
                    messages_in_last_day += 1

                if messages_in_last_month > 100 and not hourglass_added:
                    await message.add_reaction('⏳')
                    hourglass_added = True

            embed.add_field(name=f'{messages_in_last_day} messages in the past day', value=f'{messages_in_last_month} messages in the past month')
        elif type(channel) == discord.VoiceChannel:
            # name, icon
            embed.set_author(name=channel.name, icon_url='https://cdn.discordapp.com/attachments/166125798611353600/1098791538135404636/htsk1oy.png')
            # bitrate
            embed.add_field(name='Bitrate', value=f'{channel.bitrate / 1000} kbps')
            # user limit
            embed.add_field(name='Capacity', value=f'{channel.user_limit} users' if channel.user_limit > 0 else 'unlimited')
            # connected users
            if len(channel.members) > 0:
                embed.description = 'Currently talking:\n' + '\n'.join(f'* {member.nick or member.name}' for member in channel.members)
        elif type(channel) == discord.CategoryChannel:
            # name
            embed.set_author(name='› ' + channel.name)
        # created at
        embed.set_footer(text=f'Created at:')
        embed.timestamp = channel.created_at

        await message.channel.send(embed=embed)
        await message.remove_reaction('⏳', message.guild.me)
