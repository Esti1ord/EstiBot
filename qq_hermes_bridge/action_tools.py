"""Model-selected replacements for group commands; no transport or global authority."""
from dataclasses import dataclass, field
import json

from .text_sending import ExternalReceipt


def schema(name, description, properties=None, required=()):
    return {'type': 'function', 'function': {'name': name, 'description': description,
        'parameters': {'type': 'object', 'properties': properties or {},
                       'required': list(required), 'additionalProperties': False}}}

EXPLICIT_INTENT = {
    'jrrp': '为自己抽今日人品或今日运气分数',
    'stat': '查看机器人的运行状态、模型或功能配置',
    'show_context': '展示本群已记住的上下文',
    'daily_report': '生成或展示群聊小报、日报或统计海报',
    'wordcloud': '生成或展示本群聊天词云',
}


def intent_prefix(name):
    return f'仅在当前发言者明确要求{EXPLICIT_INTENT[name]}时调用；玩笑、习语、顺口一提和引用旧请求都不触发。'


TOOLS = [
    schema('stat', intent_prefix('stat') + '在本群展示最近成功的文本、识图、生图模型及对应耗时，近100次聊天请求主模型失败转备用的比例、本群功能开关和主动发言阈值；无需额外复述。'),
    schema('set_proactive_threshold', '机器人管理员明确要求调整本群主动发言时调用。阈值0到100，越低越容易插话，默认70；只改当前群，立即生效并保存，真实@回复不受影响。修改后自动发送确认。',
           {'threshold': {'type': 'integer', 'minimum': 0, 'maximum': 100}}, ('threshold',)),
    schema('jrrp', intent_prefix('jrrp') + '抽取并发送当前提问者的今日人品；同账号当天保持一致，不替他人抽取。'),
    schema('show_context', intent_prefix('show_context') + '用户想看你目前记住的前情时，发送当前群的简要上下文；不是检索全部历史。'),
    schema('wordcloud', intent_prefix('wordcloud') + '用户想看本群词云或高频词图片时使用；从本群已有聊天记录统计词频并发送图片，不占生图次数。默认今天，也可选择昨天或最近七天。',
           {'period': {'type': 'string', 'enum': ['today', 'yesterday', 'last_7_days']}}),
    schema('daily_report', intent_prefix('daily_report') + '用户要群聊日报、小报或某天聊天统计海报时使用；后台读取本群记录并发送图片。',
           {'day': {'type': 'string', 'maxLength': 10, 'description': 'YYYY-MM-DD；省略为今天。'}}),
    schema('sticker_catalog', '查看本地PJSK贴纸目录；省略character列角色，指定则列该角色动作。只返回给你，不发消息；不知道编号时先查。',
           {'character': {'type': 'integer', 'minimum': 1, 'maximum': 26}}),
    schema('make_sticker', '发送本地PJSK角色贴纸；省略action展示该角色动作目录，给出action则生成贴纸，可填写原样字幕。',
           {'character': {'type': 'integer', 'minimum': 1, 'maximum': 26},
            'action': {'type': 'integer', 'minimum': 1, 'maximum': 16},
            'text': {'type': 'string', 'maxLength': 80, 'description': '最多四行；不填则无字预览。'}}, ('character',)),
    schema('send_meme', '发送本群可用表情包目录中的一张表情包（可单发纯表情包接梗，或填简短 text 先发文字再发表情包）；仅当目录中的含义与适用场景完全贴切时使用，严肃问答或不确定时不用。end_turn 默认为 true，发送成功后直接完成本轮。',
           {'meme_id': {'type': 'string', 'maxLength': 16}, 'text': {'type': 'string', 'maxLength': 500},
            'reply_to': {'type': 'string', 'maxLength': 40}, 'end_turn': {'type': 'boolean'}}, ('meme_id',)),
    schema('resend_draw', '要求重新生成或重画时使用 draw。要求再次发送同一张已有图片时使用本工具；只重发本群当前请求人十分钟内保留的图片，不重新生成或扣次数。'),
    schema('sing_song', '仅在当前发言者明确要求唱歌、来两句歌或点歌时调用：填写 query（格式为“《歌名》 歌手”，如“《晴天》 周杰伦”、“《春日影》 MyGO”；若为日文或英文歌而群友说的是中文译名或俗称，优先填原语种正式歌名与歌手，如“《愛にできることはまだあるかい》 RADWIMPS”、“《花に亡霊》 ヨルシカ”、“《See You Again》 Wiz Khalifa”；不确定歌手时只填“《歌名》”；若群友只说“唱首歌”未指定曲名，选一首贴合气氛的经典中文或日漫歌填入 query）。后台实时联网搜源分离伴奏并用洛琪希声线演唱（约35秒，无固定曲库限制）。默认不填 text 直接发送歌声，禁止发“正在找伴奏/后台合成/稍等”等进度提示；仅在确需顺带回答问题（如告知刚查出的歌名）时才填简短 text。平时闲聊绝不主动唱歌。end_turn 默认为 true，发送成功后直接完成本轮。',
           {'query': {'type': 'string', 'minLength': 1, 'maxLength': 100}, 'text': {'type': 'string', 'maxLength': 300},
            'reply_to': {'type': 'string', 'maxLength': 40}, 'end_turn': {'type': 'boolean'}}, ('query',)),
    schema('moderate_user', '机器人管理员明确要求屏蔽/取消屏蔽某位群友时调用，仅当前群有效；目标用本轮people目录标记。屏蔽不是禁言或删除历史。',
           {'action': {'type': 'string', 'enum': ['block', 'unblock']},
            'person': {'type': 'string', 'maxLength': 40}}, ('action', 'person')),
]
NAMES = frozenset(t['function']['name'] for t in TOOLS)
SEND_NAMES = NAMES - {'sticker_catalog'}
POLICY = ('根据当前向你的请求自主选择功能工具，不要求用户输入斜杠指令。'
          '工具已实际发送结果或提示时可单独 finish_reply 结束，不必复述或补充总结。'
          '仅在你这边查到资料、尚未发给群聊时仍需回答；后台接单不等于送达。')


@dataclass(repr=False)
class Outputs:
    external: list[ExternalReceipt] = field(default_factory=list)
    # Cache immediate side effects per turn, including uncertain sends.
    results: dict[str, str] = field(default_factory=dict)
    speak_queued: bool = False

    @property
    def has_output(self):
        return any(receipt.message_id for receipt in self.external)


async def submit_media(event, args, *, name, epoch, outputs, submit, send_notice):
    """Share real media admission/notice receipts with the answering loop."""
    marker = ExternalReceipt()
    action_event = {**event, '_text_output_receipt': marker}
    result = json.loads(submit(action_event, args, epoch=epoch))
    if result['status'] in {'accepted', 'queued'}:
        # The existing background job fills this marker after actual delivery.
        outputs.external.append(marker)
        if name == 'speak' and result['status'] == 'queued':
            outputs.speak_queued = True
        import asyncio
        await asyncio.sleep(0)
    elif result['status'] in {'busy', 'unavailable'}:
        result['notification'] = await send_notice(action_event,
            result.get('message') or '这项功能暂不可用，请稍后再试。', epoch=epoch, tool=name)
        if marker.message_id:
            outputs.external.append(marker)
    return json.dumps(result, ensure_ascii=False)
