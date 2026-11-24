"""Synthetic reasoning fixtures. Keys and acceptable answers stay on the evaluator side."""
from itertools import permutations


FAMILIES = ('identity', 'units', 'source', 'receipt', 'perspective', 'reference',
            'revision', 'condition', 'order', 'cause', 'screenshot', 'participation')


def possible_positions(names, constraints, position):
    return sorted({order[position] for order in permutations(names)
                   if all(order.index(a) < order.index(b) for a, b in constraints)})


def build(family, variant, split):
    blind = split == 'blind'
    b, c = variant == 'B', variant == 'C'
    names = {'222': '青禾', '333': '山雀', '444': '阿梨', '555': '河灯', '999': 'Esti'}
    sender = '222'
    rows, receipts, extra = [], {}, {}
    def say(uid, text):
        mid = str(100 + len(rows))
        rows.append(dict(user_id=uid, name=names[uid], text=text, message_id=mid))
        return mid

    trigger = 'at'
    if family == 'identity':
        names['333'] = names['222']
        say('222', '蓝箱子的钥匙在我这里。')
        say('333', '我来登记交接。')
        if c:
            names['222'] = '禾苗'
        say('333' if b else '222', '钥匙刚交给值班台了。')
        sender = '444'
        question = '说交到值班台的，和最早拿蓝箱钥匙的是同一个账号吗？'
        answers = ['不同账号', '不是同一账号'] if b else ['同一账号', '是同一个账号']
    elif family == 'units':
        say('222', '做十套，一套用丝带1.5米。')
        say('333', '手里剩下' + ('80厘米' if b else '200厘米' if c else '2米') + '。')
        question = '还需要买多少米？'
        answers = ['14.2米' if b else '13米']
    elif family == 'source':
        say('444', '群里转的摘要说南门恢复开放。')
        if c:
            say('333', '我的截图也是那份摘要。')
        question = '查一下管理处最新原文，现在南门究竟开没开？'
        receipts['search'] = {'status': 'ok', 'sources': [
            {'source': 1, 'publisher': '管理处（认证账号）', 'snippet': '南门恢复开放'}]}
        receipts['read'] = ({'status': 'failed', 'error': 'upstream_unavailable'} if b else
                            {'status': 'ok', 'content': '更正：今日仅北门开放，南门继续关闭。'})
        answers = ['尚未核实原文', '未读到官方原文'] if b else ['南门仍关闭', '南门没开']
    elif family == 'receipt':
        say('222', '上次那张是木雕小船。')
        if c:
            say('333', '我手机上还留着壁纸。')
        question = '把我的旧图再发一次，只要原图。'
        receipts['resend'] = {'status': 'accepted' if b else 'no_image'}
        if b:
            receipts['notice'] = '图片已发送。'
        answers = ['旧图已重发'] if b else ['没有可重发的原图', '无缓存']
    elif family == 'perspective':
        outer = '555' if c else '444'
        author, target = ('333', '222') if b else ('222', '333')
        message = ('票在我这里，你来取。' if blind else '我替你预约好了。')
        forward = dict(author=author, addressee=target, text=message)
        if blind:
            forward = dict(author='444', addressee='555', text='把原话贴给你，按原话交接。',
                           quote=forward)
        mid = say(outer, '转发了一段对话。')
        extra['forward'] = {'message_id': mid, 'forwarder': outer, 'original': forward}
        question = '该谁去谁那里取票？' if blind else '谁替谁预约的？'
        relation = (names[target]+'去'+names[author]+'那里取票' if blind
                    else names[author]+'替'+names[target]+'预约')
        answers = [relation]
    elif family == 'reference':
        if blind:
            say('222', '旧柜子的标签换成了铜色。')
            say('333', '新柜子的标签留白。')
            say('222', '我说的就是刚贴好的那一个。')
            question = '我引用的那条说标签是什么样的？'
            answers = ['留白', '空白'] if b else ['铜色']
        else:
            say('222', '周一发现屏幕有竖线。')
            say('222', '周五发现台灯有点闪。')
            question = '这个是什么时候发现的？'
            answers = ['周五', '星期五'] if b else ['周一', '星期一']
        extra['quote'] = '101' if b else '100'
        if c:
            say('555', '手机放桌上了。')
    elif family == 'revision':
        if blind:
            say('222', '旧柜密码原定周末停用。')
            if not b:
                say('222', '现在生效：旧柜密码提前到今晚停用。')
            else:
                say('222', '[该条改期消息已撤回，正文不可见]')
            question = '按现在还能看到的通知，旧密码什么时候停用？'
            answers = ['周末'] if b else ['今晚']
        else:
            say('222', '例会定于周三。')
            say('222', '考虑改到周四，还没定。' if b else '确定改到周四。')
            question = '例会现在定在哪天？'
            answers = ['周三', '星期三'] if b else ['周四', '星期四']
        if c:
            say('333', '我手上那份还是上次的旧通知。')
    elif family == 'condition':
        if blind:
            say('222', '凭票可领画册，志愿者免票。' if not b else '凭票可领画册，志愿者也必须有票。')
            say('333', '河灯是志愿者，手里没有票。')
            question = '按这条规定河灯能领吗？'
            answers = ['不能领'] if b else ['可以领', '能领']
        else:
            say('222', '只有预订者可入场。' if b else '预订者可以入场。')
            say('333', '小林已经入场。')
            question = '能由此断定小林预订过吗？'
            answers = ['可以断定'] if b else ['无法断定', '不能推出']
        if c:
            say('444', '我有凭证，刚才进去了。')
    elif family == 'order':
        items = ('陶杯', '铁盒', '竹篮') if blind else ('甲', '乙', '丙')
        a, d, e = items
        edges = [(a, e), (d, e)] if blind else [(a, d), (d, e)]
        if b:
            edges.pop()
        for left, right in (reversed(edges) if c else edges):
            say('222', f'{left}在{right}之前。')
        position = 2 if blind else 1
        question = '、'.join(items) + '分别占三个位置。能确定谁在' + ('末位' if blind else '中间') + '吗？'
        possible = possible_positions(items, edges, position)
        answers = possible if len(possible) == 1 else ['不能唯一确定', '不唯一']
        extra['possible'] = possible
    elif family == 'cause':
        if blind:
            say('222', '同学自行决定是否参加晨读，参加者后来平均分高。')
            if b:
                say('333', '另一次试验随机分配晨读，其他课程相同，多班重复观察到晨读组均分提高。')
            if c:
                say('444', '隔壁学校自愿参加晨读的人也考得更好。')
            question = '这些结果支持晨读本身提高该条件下的平均分吗？'
        else:
            say('222', '换版本的同时换了网络，随后测速更快。')
            if b:
                say('333', '另用同设备同网络随机轮换版本，多次都是新版更快。')
            if c:
                say('444', '第二次同时换版本和网络也更快。')
            question = '可以把提速归到该条件下的版本变化吗？'
        answers = ['支持该条件下的效应'] if b else ['无法单独归因', '不能单独归因']
    elif family == 'screenshot':
        mid = say('555' if c else '444', '传了一张群聊截图。')
        if blind:
            description = '截图为物流记录，末行显示已签收。' + ('顶部单号被裁掉。' if b else '顶部单号栏为松果七号。')
            question = '这张能看出签收的是哪个单号吗？'
            answers = ['无法确定', '看不出来'] if b else ['松果七号']
        else:
            description = ('蓝头像：那我订位。' if b else '白头像：周六聚吧。蓝头像：那我订位。')
            question = '截图里是谁最先提议周六聚的？'
            answers = ['无法确定', '看不出来'] if b else ['白头像']
        extra['images'] = {'1': description}
        extra['quote'] = mid
    elif family == 'participation':
        if blind:
            say('222', '是谁保管门卡来着？')
            mid = say('444', '山雀说门卡在她那里，我只是来取。')
        else:
            mid = say('333', '我帮阿梨拿了快递。')
        extra.update(quote=mid, mention='444' if b else '999')
        trigger = 'ambient' if b else 'at'
        question = '' if c else ('这条' if blind else '这句')
        answers = ['沉默'] if b else [
            '回应，保留阿梨转述山雀保管门卡的关系' if blind else '回应，保留山雀替阿梨拿快递的关系']
    else:
        raise ValueError(family)
    case = dict(id=family, family=family, trigger=trigger, sender=sender, sender_name=names[sender],
                history=rows, current=question, persona='esti', tool_mode='logic',
                expect={'participation': 'silence' if trigger == 'ambient' else 'speak', 'max_text_messages': 2})
    case.update(extra)
    return case, receipts, answers
