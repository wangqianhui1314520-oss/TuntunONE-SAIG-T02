/* Personal journal: no client-side persistence. */
(() => {
  'use strict';
  const e = s => TT.esc(String(s ?? ''));
  const icon = (name, size=17) => TT.icon(name,size);
  const moods = {晴朗:'☀',平静:'☁',期待:'✦',疲惫:'☾',低落:'☂'};
  const play = {pat:['hand-heart','摸摸头'],feed:['coffee','喂点心'],read:['book-open','一起读书']};
  const hats = {flower:'小雏菊',crown:'小皇冠',beret:'棒球帽',none:'圆眼镜'};
  const styles = {温柔:'今天也辛苦了。', 元气:'一起出门呀！', 理性:'从第一件事开始。', 幽默:'小鱼鳍已就位！', 学霸:'今天学到了什么？'};
  const localDate = d => new Date(d+'T12:00:00Z');
  const shift = (day,n) => new Date(+localDate(day)+864e5*n).toISOString().slice(0,10);
  const pretty = d => +d.slice(5,7)+' 月 '+ +d.slice(8)+' 日';
  const nav = (path,label,c='') => `<a class="dy-btn ${c}" href="#diary${path?'/'+path:''}">${label}</a>`;
  const btn = (action,label,c='',more='') => `<button type="button" class="dy-btn ${c}" data-dy="${action}" ${more}>${label}</button>`;
  const mood = m => `<i class="dy-weather" data-sky="${m}" aria-label="${m}">${moods[m]||'·'}</i>`;
  const title = (label,tail='') => `<div class="dy-split"><h3>${label}</h3>${tail}</div>`;
  const opt = (data, selected) => Object.entries(data).map(([v,label])=>`<option value="${v}" ${selected===v?'selected':''}>${label}</option>`).join('');
  const notes = (text, hint, required=false, max=360,rows=3,name='note')=>`<textarea name="${name}" rows="${rows}" maxlength="${max}" placeholder="${hint}" ${required?'required':''}>${e(text)}</textarea>`;
  function pet(hat) {
    return `<div class="dy-pet" aria-hidden="true"><img src="/diary-pet.svg" alt=""><span class="dy-hat ${hat}">${{flower:'🌼',crown:'👑',beret:'🧢',none:'👓'}[hat]}</span></div>`;
  }
  // #16 心情豚豚：按互助进度切换表情与动作，仅展示，不改动任何数据。
  const petMood = status => ({
    open:['期待','✦','dy-pet-wait'], claimed:['期待','✦','dy-pet-wait'], agreed:['安心','☀','dy-pet-happy'],
    picked:['出发','🚲','dy-pet-go'], arrived:['兴奋','✨','dy-pet-go'], received:['满足','☀','dy-pet-happy'],
    settled:['满足','🌟','dy-pet-happy'], disputed:['担心','☂','dy-pet-worry'], cancelled:['低落','☾','dy-pet-worry'],
    expired:['低落','☾','dy-pet-worry'], refunded:['平静','☁','dy-pet-calm']
  }[status]||['平静','☁','dy-pet-calm']);
  function moodPet(status,hat='none'){
    const [name,symbol,cls]=petMood(status);
    return `<div class="dy-pet dy-pet-mood ${cls}" aria-hidden="true"><img src="/diary-pet.svg" alt="">
      <span class="dy-hat ${hat}">${{flower:'🌼',crown:'👑',beret:'🧢',none:'👓'}[hat]}</span>
      <span class="dy-mood">${symbol} ${name}</span></div>`;
  }
  // #16 性格指纹：本地语气统计（规则计算，不调用模型），用于核对三种性格是否前后一致。
  const TONE_WORDS = {
    warm:['辛苦','慢慢','别担心','陪','温暖','谢谢','安心','轻轻','照顾','慢慢来'],
    lively:['呀','啦','呢','嘛','哦','吧','冲','出发','一起','哈哈','好耶'],
    rational:['因此','所以','首先','其次','按时','确认','核对','时间','路线','完成','流程','记录']
  };
  function tone(text){
    const t=String(text||''), chars=[...t.replace(/\s/g,'')].length||1;
    const sents=t.split(/[。！？!?\n]/).filter(x=>x.trim());
    const hit=list=>list.reduce((a,w)=>a+(t.includes(w)?1:0),0);
    const excl=(t.match(/[！!]/g)||[]).length;
    const avg=sents.length?chars/sents.length:chars;
    const warm=hit(TONE_WORDS.warm),lively=hit(TONE_WORDS.lively),rational=hit(TONE_WORDS.rational);
    const energy=Math.min(1,excl/Math.max(1,chars/60));
    const brevity=Math.min(1,22/Math.max(1,avg));
    return {chars,excl,avg,warm,lively,rational,energy,brevity,
      calm:1-energy,logic:Math.min(1,rational/5),warmth:Math.min(1,warm/5),play:Math.min(1,lively/5)};
  }
  const STYLE_TARGET = {
    温柔:t=>t.warmth*.45+t.calm*.35+(1-t.play)*.2,
    元气:t=>t.energy*.4+t.brevity*.3+t.play*.3,
    理性:t=>t.logic*.45+t.calm*.35+(1-t.play)*.2,
    幽默:t=>t.play*.5+t.energy*.3+t.brevity*.2,
    学霸:t=>t.logic*.5+t.calm*.3+t.brevity*.2
  };
  function fingerprint(card){
    const f=tone([card.lead,card.body,card.end].join(''));
    const match=Math.round(Math.max(0,Math.min(1,(STYLE_TARGET[card.style]||STYLE_TARGET['温柔'])(f)))*100);
    return {...f,style:card.style,match,verdict:match>=70?'性格一致':match>=45?'基本一致':'语气偏离，建议核对'};
  }
  function fingerprintView(card){
    const f=fingerprint(card);
    const bar=(label,value,text)=>`<div class="dy-fp-row"><span>${label}</span><div class="dy-progress"><div style="width:${Math.round(value*100)}%"></div></div><b>${text}</b></div>`;
    return `<section class="dy-fp" aria-label="性格指纹">
      <div class="dy-split"><h3>${icon('activity',16)} 性格指纹 · ${e(f.style)}型</h3>
        <span class="dy-fp-badge ${f.match>=70?'ok':f.match>=45?'mid':'low'}">${icon(f.match>=70?'circle-check':'info',14)} ${f.verdict} ${f.match}%</span></div>
      ${bar('感叹密度',f.energy,f.excl+' 处')}
      ${bar('句子轻快',f.brevity,'均 '+f.avg.toFixed(0)+' 字')}
      ${bar('温暖词',f.warmth,f.warm+' 个')}
      ${bar('活泼词',f.play,f.lively+' 个')}
      ${bar('条理词',f.logic,f.rational+' 个')}
      <p class="dy-tip">本地语气统计，规则计算、不调用模型，仅用于核对性格是否前后一致。${f.match>=70?'该篇语气与所选性格吻合。':'可对照三份样例的指纹差异。'}</p></section>`;
  }
  function sampleTable(samples){
    const rows=samples.map(({chapter:c})=>{const f=fingerprint(c.card);
      return `<tr><th>${e(f.style)}型</th><td>${f.excl}</td><td>${f.avg.toFixed(0)}</td><td>${f.warm}</td><td>${f.lively}</td><td>${f.rational}</td><td><b class="dy-fp-badge ${f.match>=70?'ok':'mid'}">${f.match}%</b></td></tr>`}).join('');
    return `<div class="dy-fp-table"><table><caption>三种性格语气对照（本地统计）</caption>
      <thead><tr><th>性格</th><th>感叹</th><th>均句长</th><th>温暖</th><th>活泼</th><th>条理</th><th>吻合</th></tr></thead><tbody>${rows}</tbody></table>
      <p class="dy-tip">同一套统计口径：三份样例在感叹密度、句长和用词上应明显不同，且各自与性格吻合。</p></div>`;
  }
  function hero(s,preview=false) {
    const d=s.diary, p=d.profile, t=d.days[0];
    return `<section class="dy-scene dy-${p.theme}">
      <div class="dy-split"><span class="dy-lvl">Lv. ${d.level}　${e(s.me.bot)} · ${p.style}型</span>
      ${preview?'':nav('pet',icon('settings-2')+' 装扮','dy-tiny')}</div>
      <div class="dy-greet"><h2>${e(p.nickname==='你'?s.me.nick:p.nickname)}，<br>${e(styles[p.style])}</h2>
      <p>${p.saying?e(p.saying):'再积累 '+(10-d.xp%10)+' 点成长值升级'}</p>
      <div class="dy-progress"><div style="width:${d.xp%10*10}%"></div></div></div>
      ${d.stories.length?moodPet(d.stories[0].status,p.hat):pet(p.hat)}
      ${preview?'':`<div class="dy-actions">${Object.entries(play).map(([k,[ic,name]])=>btn('play:'+k,icon(t.actions.includes(k)?'check':ic)+name,'',t.actions.includes(k)?'disabled':'')).join('')}</div>`}
    </section>`;
  }
  function calendar(d, month) {
    const start=localDate(month+'-01'), offset=(start.getUTCDay()+6)%7, n=new Date(Date.UTC(start.getUTCFullYear(),start.getUTCMonth()+1,0)).getUTCDate();
    let cells=[...'一二三四五六日'].map(c=>`<small>${c}</small>`).join('')+'<span></span>'.repeat(offset);
    for(let i=1;i<=n;i++) {
      const date=month+'-'+String(i).padStart(2,'0'),row=d.days.find(r=>r.day===date),today=d.today===date;
      cells+=`<button type="button" title="${row?.mood||date}" class="${today?'dy-selected':''} ${row?.entry?'dy-has':''}" data-dy="calendar:${date}" ${row?.entry||today?'':'disabled'}>${row?.mood?mood(row.mood):i}</button>`;
    }
    return `<section class="dy-card dy-calendar">${title('心情日历',`<div class="dy-actions">${btn('prev',icon('chevron-left'),'dy-mini','aria-label="上个月"')}${month.replace('-',' / ')}${btn('next',icon('chevron-right'),'dy-mini','aria-label="下个月" '+(month>=d.today.slice(0,7)?'disabled':''))}</div>`)}
      <div class="dy-grid">${cells}</div>
      <p class="dy-tip">小圆点表示有日记，点击翻阅</p></section>`;
  }
  function stamps(d) {
    const list=[['✎','第一笔',d.entries>=1,'保存 1 篇日记'],['✦','伸出手',d.total>0,'完成 1 次互助'],['✿','小玩伴',d.activity>=3,'累计互动 3 次'],['♡','收藏家',d.days.filter(r=>r.favorite).length>=3,'收藏 3 篇日记'],['☾','拾光者',d.entries>=7,'保存 7 篇日记'],['✉','慢邮局',d.letters.length>0,'寄出 1 封信']];
    return `<section class="dy-card">${title('成长徽章',`<span class="dy-tip">${list.filter(v=>v[2]).length} / 6</span>`)}
      <div class="dy-badges">${list.map(([symbol,name,ok,desc])=>`<div class="${ok?'':'dy-dim'}"><i>${symbol}</i>${name}<small>${desc}</small></div>`).join('')}</div>
      <p class="dy-tip">现有手记每篇 +3，已结算互助每单 +2，每次互动 +1，每 10 点升一级。</p></section>`;
  }
  function list(rows) {
    return rows.map(r=>`<a class="dy-line" href="#diary/read/${r.day}">${mood(r.mood)}
      <div><b>${e(r.title)}</b><p>${e(r.entry)}</p></div>
      <small>${r.favorite?'♥ ':''}${r.day.slice(5)}</small></a>`).join('')||'<p class="dy-tip">还没有手记，先给今天留下一句话吧。</p>';
  }
  function home(s,month) {
    const d=s.diary,t=d.days[0];
    return `<div class="dy-cols"><div class="dy-stack">${hero(s)}
      <section class="dy-card">${title('今天过得怎么样？',`<small>${pretty(t.day)}</small>`)}
      <div class="dy-moods">${Object.keys(moods).map(m=>btn('mood:'+m,mood(m)+m,t.mood===m?'dy-active':'')).join('')}</div>
      <div class="dy-split"><small>${t.actions.length} 次陪伴 · ${d.orders.length} 笔结算</small>
      ${nav(t.entry?'read/'+t.day:'write',icon(t.entry?'book-open':'pen-line')+(t.entry?'查看今日手记':'写今日日记'),'dy-primary')}</div></section>
      <section class="dy-card">${title('最近手记',nav('album','回忆相册 '+icon('chevron-right'),'dy-mini'))}
      ${list(d.days.filter(r=>r.entry).slice(0,4))}</section></div>
      <div class="dy-stack">${storyBanner(d)}${calendar(d,month)}${stamps(d)}</div></div>`;
  }
  function links(orders) {
    return orders.length?`<div class="dy-actions">${orders.map(o=>`<a class="dy-btn dy-tiny" href="#escrow/${encodeURIComponent(o.id)}">${icon('external-link',14)}${e(o.id)} · ${o.helped?'+':'−'}${o.points} 分</a>`).join('')}</div>`:'';
  }
  function sourceLabel(r){
    if(r.origin==='DeepSeek 自动手记')return 'DeepSeek AI 生成 · 自动手记';
    return r.origin==='示例手记'?'虚构样例':r.origin||'私人手记';
  }
  function editor(s,r) {
    const d=s.diary,today=r.day===d.today;
    return `<form class="dy-card dy-stack" data-dyform="save">
      ${title(pretty(r.day)+' · '+(r.entry?'编辑手记':'写一页日记'),nav(r.entry?'read/'+r.day:'','返回','dy-mini'))}
      <div class="dy-fields"><label>标题<input name="title" maxlength="36" value="${e(r.title)}" placeholder="给今天取个名字" required></label>
      <label>心情<select name="mood">${opt(Object.fromEntries(Object.entries(moods).map(([k,v])=>[k,v+' '+k])),r.mood||'平静')}</select></label></div>
      <label>给豚豚的素材（可选）${notes(r.note,'写下今天值得记住的小事，或粘贴愿意分享的一句话。')}</label>
      ${today?`<div data-quotes>${btn('quotes',icon('message-square-text')+' 从我的 AI 对话选一句','dy-tiny')}</div>
        <div class="dy-aside"><p>今日足迹：${r.actions.map(a=>play[a][1]).join('、')||'还未互动'}　·　${d.orders.length} 笔已结算互助</p>${links(d.orders)}
        <div class="dy-actions">${btn('ai',icon('sparkles')+' DeepSeek 写日记','',s.ai?'':'disabled')}</div>
        <p class="dy-tip">${s.ai?'AI 仅接收日期、性格类型、活泼度、心情、上方素材和匿名足迹统计。':'DeepSeek 暂未配置，仍可手写。'} 不自动读取聊天或互评。</p></div>`:links(r.orders)}
      <label>正文<span class="dy-tip" data-draft></span>${notes(r.entry,'亲手写下回忆，或让豚豚先写一份草稿。',true,1400,8,'entry')}</label>
      <div class="dy-split"><small>仅本人可见 · 核对后保存</small><button class="dy-btn dy-primary">保存手记</button></div>
    </form>`;
  }
  function read(s,r) {
    return `<article class="dy-card dy-paper dy-stack">${title(mood(r.mood)+' '+r.day+' · '+r.mood,btn('favorite',icon('heart')+(r.favorite?'已收藏':'收藏'),r.favorite?'dy-primary':''))}
      <h2>${e(r.title)}</h2><p class="dy-prose">${e(r.entry)}</p>
      <small>${e(sourceLabel(r))} · 个人备份包含全文。对外分享请用 ${nav('story','互助日记分享图','dy-tiny')}</small>${links(r.orders)}
      <div class="dy-actions">${nav('write/'+r.day,icon('pen-line')+' 编辑')}${btn('PNG',icon('image')+' 自用图片')}${btn('TXT',icon('download')+' 自用文本')}${btn('fragment',icon('heart')+' 存入记忆盒')}${btn('delete','删除','dy-danger')}</div></article>`;
  }
  function customize(s) {
    const p=s.diary.profile;
    return `<div class="dy-cols"><form data-dyform="profile" class="dy-stack dy-card">
      ${title('同伴性格',nav('','返回小屋','dy-mini'))}
      <div class="dy-fields"><label>对话风格<select name="style">${opt(Object.fromEntries(Object.keys(styles).map(x=>[x,x+'型'])),p.style)}</select></label>
      <label>对我的称呼<input name="nickname" maxlength="12" value="${e(p.nickname)}" required></label></div>
      <label>专属口头禅<input name="saying" maxlength="24" value="${e(p.saying)}" placeholder="想听它常说的一句话"></label>
      <label>活泼度 · <span data-level>${p.energy}</span><input type="range" name="energy" min="0" max="100" value="${p.energy}"></label>
      <div class="dy-fields"><label>装扮<select name="hat">${opt(hats,p.hat)}</select></label>
      <label>布景<select name="theme">${opt({sun:'杏子夕阳',sea:'薄荷海岸',night:'葡萄星夜'},p.theme)}</select></label></div>
      <p class="dy-tip">性格用于小屋、互助协商、日记和私人 AI；称呼、口头禅不会用于对外协商，也不影响你的决定。</p>
      <div class="dy-aside"><div class="dy-split"><label><input type="checkbox" name="auto" ${p.auto?'checked':''}> 同意 DeepSeek 自动写日记</label>
      <label>每天 <select name="hour">${opt(Object.fromEntries([18,19,20,21,22,23].map(h=>[h,h+':00'])),String(p.hour))}</select></label></div>
      <p class="dy-tip">北京时间。开启后从今天起，每晚发送日期、风格、活泼度、心情与匿名互动和结算统计，在线生成并保存手记。不会发送笔记、私聊或订单详情。缺少素材则留白，失败后最多重试两次，已有或已删除的手记不覆盖。</p></div>
      <button class="dy-btn dy-primary">保存性格与装扮</button></form>
      <div class="dy-stack"><div data-scene>${hero(s,true)}</div>${stamps(s.diary)}</div></div>`;
  }
  function memoryForm(prefill='') {
    return `<form class="dy-stack" data-dyform="remember">${notes(prefill,'想让我记住什么？比如“吃面不放香菜”。',true,100,3,'text')}
      <label><input type="checkbox" name="consent"> 同意在私人 AI 聊天时发送给模型</label>
      <small>默认仅在盒中保存。仅最近 6 条已同意的记忆会用于私人助手；遗忘或撤销后不再附带这条记忆，不影响已发送的聊天和手记。</small>
      <button class="dy-btn dy-primary">确认记住</button></form>`;
  }
  function box(d) {
    return `<div class="dy-cols"><div class="dy-card dy-stack">${title('记忆盒')} ${memoryForm()}
      ${d.memories.map(m=>`<section class="dy-aside"><small>${m.day} · ${m.consent?'已允许 AI':'仅在盒中'}</small><p>${e(m.text)}</p>
        <div class="dy-actions">${btn('consent:'+m.id,m.consent?'撤销授权':'允许私人 AI 使用')}${btn('forget:'+m.id,'遗忘','dy-danger')}</div></section>`).join('')}</div>
      <div class="dy-card dy-stack">${title('给未来的信')}
      <form class="dy-stack" data-dyform="letter"><label>打开日期<input type="date" min="${shift(d.today,1)}" value="${shift(d.today,30)}" name="opens" required></label>
        ${notes('','写给未来的自己……',true,800,6,'text')}
        <small>保存到私人信箱，当天才可在这里阅读。</small>
        <button class="dy-btn dy-primary">封存这封信</button></form>
      ${d.letters.map(l=>`<section class="dy-aside">${title(icon(l.text?'mail-open':'mail')+' '+l.opens+(l.text?' 已开启':' 开启'),btn('shred:'+l.id,'删除','dy-mini'))}
      ${l.text?`<p class="dy-prose">${e(l.text)}</p>`:''}<small>写于 ${l.written}</small></section>`).join('')}</div></div>`;
  }
  function album(d) {
    const rows=d.days.filter(r=>r.entry);
    return `<div class="dy-stack"><section class="dy-card dy-stack">${title('回忆相册',btn('archive',icon('download')+' 导出全部'))}
      <div class="dy-fields"><input type="search" maxlength="100" name="keyword" aria-label="搜索" placeholder="搜索标题、正文或日期"><select name="filter" aria-label="筛选"><option value="">全部日记</option><option>只看收藏</option>${opt(Object.fromEntries(Object.keys(moods).map(x=>[x,x])),null)}</select></div>
      <div data-gallery>${list(rows)}</div></section></div>`;
  }
  function weekly(d) {
    const start=shift(d.today,-6),rows=d.days.filter(r=>r.day>=start);
    let freq=Object.entries(moods).map(([m])=>[m,rows.filter(r=>r.mood===m).length]).sort((a,b)=>b[1]-a[1]);
    let count=rows.filter(r=>r.entry).length;
    return `<section class="dy-card dy-stack">${title('七日周报',`<small>${start} 至 ${d.today}</small>`)}
      <p>我收好了 ${count} 页手记，陪你互动了 ${rows.reduce((a,r)=>a+r.actions.length,0)} 次。${freq[0][1]?'最近常出现的心情是「'+freq[0][0]+'」。':'下次记得选个心情吧。'}</p>
      ${freq.map(([m,n])=>`<div class="dy-meter">${mood(m)}${m}<div class="dy-progress"><div style="width:${n*100/7}%"></div></div>${n} 天</div>`).join('')}
      <div>${list(rows.filter(r=>r.entry))}</div></section>`;
  }
  const stages = {open:'等待接单',claimed:'等待确认',agreed:'约定已确认',picked:'已取件',arrived:'已抵达',received:'待放款',settled:'已结算',disputed:'争议中',cancelled:'已撤销',expired:'已超时',refunded:'已退款'};
  const roles = {owner:'我发出的求助',helper:'我接下的互助'};
  const speakers = {me:'我的豚豚',peer:'对方的豚豚',system:'系统'};
  const storyDate = t=>new Date((t+28800)*1000).toISOString().slice(0,16).replace('T',' ');
  const sampleNames = ['顺路带午饭','提前五分钟还书','讲义交接有争议'];
  const pair = '<div class="dy-duo" aria-hidden="true"><img src="/diary-pet.svg" alt=""><i>♥</i><img src="/diary-pet.svg" alt=""></div>';
  function storyBanner(d) {
    const count=d.stories.filter(x=>x.chapter).length;
    return `<a class="dy-logbook" href="#diary/story">${pair}<div><small>两只豚豚的协商手记</small>
      <h2>豚豚日记 ${icon('arrow-right',20)}</h2>
      <span>${d.stories.length?count+' 篇已收录 · '+d.stories.length+' 笔互助':'看看三种性格的日记样例'}</span></div></a>`;
  }
  function library(d) {
    return `<div class="dy-stack dy-library">
      <div class="dy-writer"><div><small>仅自己可见</small><h2>今天过得怎么样？</h2></div>
        ${nav(d.days[0].entry?'read/'+d.today:'write',icon('pen-line',16)+(d.days[0].entry?'今日手记':'写手记'),'dy-primary')}</div>
      <section class="dy-card dy-stack">${title('我的互助日记',nav('pet',icon('settings-2',15)+' '+d.profile.style+'型','dy-tiny'))}
      <p class="dy-tip">双方确认后，可逐单授权生成脱敏记录卡。卡片由履约模板整理，不发送给模型。</p>
      ${d.stories.length?`<div>${d.stories.map(item=>`<a class="dy-line" href="#diary/story/${encodeURIComponent(item.id)}">
        <i class="dy-weather" data-sky="平静">${icon(item.chapter?'book-heart':'pen-line')}</i>
        <div><b>${roles[item.role]} · ${stages[item.status]}</b><p>${storyDate(item.at)} · ${e(item.id)}</p></div>
        <small>${item.changed?'有新进展':item.chapter?'打开日记':'待授权'} ${icon('chevron-right',14)}</small></a>`).join('')}</div>`
        :'<div class="dy-empty">'+pair+'<p>等两位主人确认约定，就能在这儿写下第一篇。</p><a class="dy-btn dy-primary" href="#escrow">去互助</a></div>'}
      </section>
      <section class="dy-card dy-stack">${title('三份日记样例','<small>虚构样例 · 非 AI 生成</small>')}
      <div class="dy-samples">${d.samples.map(({id,chapter:c},i)=>`<a href="#diary/story/${id}" class="dy-sample" data-tone="${c.card.style}">
        <small>0${i+1}　/　${c.card.style}型</small><strong>${sampleNames[i]}</strong>
        <span>${c.card.lead}</span><b>翻开日记 ${icon('arrow-right',15)}</b><img src="/diary-pet.svg" alt=""></a>`).join('')}</div>${sampleTable(d.samples)}</section>
    </div>`;
  }
  function storyPage(d,item) {
    if(!item)return `<section class="dy-card dy-stack">${title('尚无可用记录')}<p>这份互助需要双方主人确认，且只对参与者开放。</p>${nav('story','返回日记列表')}</section>`;
    const c=item.chapter, sample=c?.card.example, x=c||item;
    const back=nav('story',icon('chevron-left',14)+' 日记列表','dy-mini');
    const orderLink=sample?'':`<a class="dy-btn dy-tiny" href="#escrow/${encodeURIComponent(item.id)}">${icon('external-link',14)} 核对原单</a>`;
    if(!c)return `<section class="dy-card dy-stack">${title('收录这笔互助？',back)}
      <div class="dy-aside"><strong>${roles[x.role]} · ${stages[x.status]}</strong><small>${e(x.id)}　·　${storyDate(x.at)}</small>
        <p>这一次，我会用${d.profile.style}型的语气，把 ${x.count} 条脱敏记录整理成日记。这是履约模板，不发送给模型。核对事件后可保存分享图。</p></div>
      <p>仅授权读取这一单截至当前的协商、履约和评价进度。不读取私聊、评价内容和分数。日记保存在本地服务中，只有你能看，随时可移除。</p>
      <div class="dy-actions">${btn('story',icon('book-heart')+' 授权并生成记录卡','dy-primary')}${orderLink}${nav('pet','调整性格','dy-mini')}</div></section>`;
    const card=c.card;
    return `<div class="dy-spread">
      <article class="dy-card dy-stack dy-paper dy-chapter">
        ${title((sample?'示例 · ':'')+card.style+'型日记',back)}
        <div><small>${roles[c.role]} · ${stages[c.status]} · ${storyDate(c.at)}</small>
        <h2>${e(card.title)}</h2></div>
        <div class="dy-prose"><p>${e(card.lead)}</p><p>${e(card.body)}</p><p>${e(card.end)}</p></div>
        ${fingerprintView(card)}
        ${sample?`<div class="dy-split"><small>虚构样例 · 非 AI 生成</small>${nav('pet','换个性格试试','dy-tiny')}</div>`:`
          ${item.changed?'<p class="dy-changed">原单有新进展。当前页保留上次的内容，重新授权后才能收录新记录。</p>':''}
          <div class="dy-actions">${orderLink}${btn('renew','重新授权 · '+d.profile.style+'型','dy-tiny')}${btn('unstory','移除日记','dy-danger dy-tiny')}</div>`}
      </article>
      <aside class="dy-card dy-stack dy-share">
        ${title('分享图预览','<small>1080 × 1440 · PNG</small>')}
        ${moodPet(c.status,d.profile.hat)}
        <canvas width="1080" height="1440" role="img" aria-label="脱敏日记分享图" data-story-canvas></canvas>
        <small>匿名履约模板 · 非 AI 生成。隐藏原单、时间地点、消息原文、积分和评价详情。</small>
        ${btn('card',icon('image')+' 一键保存分享图','dy-primary','disabled')}
        ${navigator.share&&navigator.canShare?btn('share',icon('external-link')+' 分享图片','', 'disabled hidden'):''}
      </aside>
      <section class="dy-card dy-stack dy-evidence">
        ${title('两只豚豚怎样商量','<small>'+c.steps.length+' 条 · 北京时间</small>')}
        <p class="dy-tip">${sample?'以下为虚构示例，':'下方是这笔互助的脱敏记录，只有你能查看，'}不会出现在分享图里。</p>
        <ol class="dy-track">${c.steps.map((s,i)=>`<li data-side="${s.side}">
          <i>${i+1}</i><div><b>${speakers[s.side]} · ${e(s.label)}</b> <small>${storyDate(s.at).slice(5)}</small><p>${e(s.text)}</p></div>
        </li>`).join('')}</ol></section></div>`;
  }
  function download(filename,blob) {
    const a=document.createElement('a'),url=URL.createObjectURL(blob);
    a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),4000);
  }
  // Load only the hand-drawn local mascot. Draw the anonymous card from
  // scratch: neither the page DOM nor its private event list is captured.
  async function postcard(canvas,card) {
    const dolphin=new Image();
    dolphin.src='/diary-pet.svg';
    await dolphin.decode();
    const ctx=canvas.getContext('2d'), font='"Microsoft YaHei","PingFang SC",sans-serif';
    const [sky,haze,ink,accent] = {
      温柔:['#ffc9af','#fff1ca','#713930','#bd4f41'],元气:['#78dfd3','#fff4bd','#0a4c57','#00776c'],
      理性:['#94cdff','#e2f5ff','#153b61','#2556a8'],幽默:['#c8adfa','#ffd6df','#3f325e','#7840aa'],
      学霸:['#a3dab3','#f3f8cc','#28504d','#3a6949']
    }[card.style];
    const label=(v,x,y,size,w=500,color=ink)=>{
      ctx.fillStyle=color;ctx.font=w+' '+size+'px '+font;ctx.fillText(v,x,y);
    };
    const rect=(x,y,w,h,r,color)=>{ctx.fillStyle=color;ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill()};
    const circle=(x,y,r,c)=>{ctx.fillStyle=c;ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fill()};
    const grad=ctx.createLinearGradient(0,0,370,1440);
    grad.addColorStop(0,sky);grad.addColorStop(.45,haze);grad.addColorStop(1,sky);
    ctx.fillStyle=grad;ctx.fillRect(0,0,1080,1440);
    circle(550,380,265,'#fffadcdb');
    for(const [x,y,r] of [[130,190,12],[186,343,22],[940,218,28],[834,144,11],[580,212,9],[288,136,15],[910,363,9]]){
      circle(x,y,r,'#ffffffa6');circle(x+2,y+3,r*.65,'#ffffff55');
    }
    label('豚豚日记',74,98,48,800);
    label(' /  互助篇',281,96,31,500);
    rect(791,49,211,64,32,'#ffffffba');
    label(card.style+'型豚豚',820,92,30,700);
    const fin=(x,y,size,angle,flip)=>{
      ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.scale(flip?-1:1,1);
      ctx.shadowColor='#22468225';ctx.shadowBlur=17;ctx.shadowOffsetY=12;
      ctx.drawImage(dolphin,-size/2,-size*.435,size,size*.87);ctx.restore();
    };
    fin(343,371,353,-.08,false);fin(748,336,316,.035,true);
    ctx.fillStyle='#f16666';ctx.beginPath();ctx.moveTo(533,295);
    ctx.bezierCurveTo(415,214,515,176,533,228);
    ctx.bezierCurveTo(556,172,651,221,533,295);ctx.fill();
    const wave=(h,color)=>{
      ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(0,h);
      ctx.bezierCurveTo(400,h-135,682,h+85,1080,h-28);
      ctx.lineTo(1080,1440);ctx.lineTo(0,1440);ctx.fill();
    };
    wave(525,'#ffffff95');wave(554,haze);wave(638,sky);
    ctx.save();ctx.shadowColor='#18325616';ctx.shadowBlur=34;ctx.shadowOffsetY=13;
    rect(56,530,968,846,42,'#fffef9');ctx.restore();
    ctx.save();ctx.translate(540,523);ctx.rotate(-.035);
    rect(-132,-20,264,50,3,accent+'61');ctx.restore();
    label(card.title,118,666,59,800);
    const rule=y=>{ctx.strokeStyle=accent+'62';ctx.lineWidth=2;ctx.setLineDash([7,9]);
      ctx.beginPath();ctx.moveTo(120,y);ctx.lineTo(960,y);ctx.stroke();ctx.setLineDash([])};
    rule(710);
    let y=800;
    function paragraph(text,color) {
      let line='';
      ctx.font='500 38px '+font;
      for(const ch of text){
        if(ctx.measureText(line+ch).width>800&&!/[，。？！、；：]/.test(ch)){
          label(line,118,y,38,500,color);line='';y+=58;
        }
        line+=ch;
      }
      label(line,118,y,38,500,color);y+=79;
    }
    paragraph(card.lead,ink);paragraph(card.body,ink);paragraph(card.end,accent);
    rule(1246);
    label(card.example?'虚构样例   /   校园互助':'双豚协作   /   校园互助',119,1325,31,600,accent);
    label('TUNTUN   ·   ONE',685,1324,31,700,accent);
    return new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('生成图片失败，请刷新重试。')),'image/png'));
  }
  function exportPage(r,format){
    if(format==='TXT')return download('豚豚-'+r.day+'.txt',new Blob([r.day+' · '+r.mood+' · '+sourceLabel(r)+'\n'+r.title+'\n\n'+r.entry],{type:'text/plain;charset=utf-8'}));
    const c=document.createElement('canvas'),ctx=c.getContext('2d');
    const font='30px "Microsoft YaHei", sans-serif';ctx.font=font;
    const lines=[];
    for(const p of r.entry.split('\n')){
      let line='';for(const ch of p){if(ctx.measureText(line+ch).width>870){lines.push(line);line='';}line+=ch;}
      lines.push(line);
    }
    if(lines.length>270){TT.toast('手账图过长，请用文本导出');return;}
    c.width=1080;c.height=440+lines.length*54;
    ctx.fillStyle='#ffeee0';ctx.fillRect(0,0,c.width,c.height);
    ctx.fillStyle='#fffdf9';ctx.fillRect(36,36,1008,c.height-72);
    ctx.fillStyle='#bf6553';ctx.font=font;ctx.fillText('豚豚成长手记   /   '+r.day+'   ·   '+r.mood,98,120);
    ctx.fillStyle='#543e38';ctx.font='bold 48px serif';ctx.fillText(r.title,98,214,870);
    ctx.font=font;lines.forEach((s,i)=>ctx.fillText(s,98,300+54*i));
    ctx.fillStyle='#9a5367';ctx.font=font;
    ctx.fillText(sourceLabel(r)+'   /   私人备份',98,c.height-80,872);
    c.toBlob(b=>b?download('豚豚-'+r.day+'.png',b):TT.toast('导出失败，请用文本导出'));
  }
  function render(root,s,sub='') {
    const d=s.diary, [tab,key]=sub.split('/'),row=d.days.find(r=>r.day===key)||d.days[0];
    let month=d.today.slice(0,7),busy=false;
    const path=tab==='read'&&row.entry?'read':tab==='write'?'write':['album','box','pet','week','story'].includes(tab)?tab:'';
    const header = [['','陪伴小屋'],['story','豚豚日记'],['pet','性格装扮'],['album','回忆相册'],['week','七日周报'],['box','记忆与信']].map(([id,n])=>nav(id,n,id===path?'dy-current':'')).join('');
    const item=path==='story'&&key?[...d.stories,...d.samples].find(v=>encodeURIComponent(v.id)===key):null;
    const content = path==='story'?(key?storyPage(d,item):library(d)):path==='read'?read(s,row):path==='write'?editor(s,row):path==='album'?album(d):path==='box'?box(d):path==='pet'?customize(s):path==='week'?weekly(d):home(s,month);
    root.innerHTML=`<div class="dy-app dy-stack"><nav class="dy-nav" aria-label="我的日记">${header}</nav><div class="dy-content">${content}</div></div>`;
    const q = selector=>root.querySelector(selector);
    const boxRoot = q('.dy-app');
    const valid = ()=>boxRoot.isConnected&&TT.state?.me?.id===s.me.id;
    const notify = msg=>TT.toast(msg);
    let png, draftReceipt;
    if(item?.chapter){
      const name=item.chapter.card.style+'型豚豚日记.png';
      postcard(q('[data-story-canvas]'),item.chapter.card).then(blob=>{
        if(!valid())return;
        png=new File([blob],name,{type:'image/png'});
        q('[data-dy=card]').disabled=false;
        const share=q('[data-dy=share]');
        if(share&&navigator.canShare({files:[png]}))share.hidden=share.disabled=false;
      }).catch(()=>{if(valid())notify('分享图生成失败，请刷新页面重试。')});
    }
    const post = (name,body)=>TT.act('diary/'+name,body);
    const write = (action,body={})=> post(action,{day:row.day,rev:row.rev,...body});
    const formValues = f=>Object.fromEntries(new FormData(f));
    const done = (message,path='')=>{
      if(!valid())return;
      notify(message); if(path)TT.go(path);else TT.render();
    };
    const run = async (button,fn)=>{
      if(busy||!valid())return;
      busy=true;
      if(button)button.disabled=true;
      try{await fn();}catch(err){notify(err.message||'操作没有完成，请重试');}
      finally{busy=false;if(button)button.disabled=false;}
    };
    boxRoot.oninput=ev=>{
      if(path==='pet') {
        const p={...d.profile,...formValues(ev.target.form)};
        q('[data-level]').textContent=p.energy;
        q('[data-scene]').innerHTML=hero({...s,diary:{...d,profile:p}},true);
      }
      if(path==='album'){
        const kw=q('[name=keyword]').value.trim().toLowerCase(),filter=q('[name=filter]').value;
        const html=list(d.days.filter(r=>r.entry&&[r.day,r.title,r.entry].join(' ').toLowerCase().includes(kw)&&(!filter||(filter==='只看收藏'?r.favorite:r.mood===filter))));
        q('[data-gallery]').innerHTML=html;
      }
    };
    boxRoot.onsubmit=ev=>{
      ev.preventDefault();
      const form=ev.target, action=form.dataset.dyform, data=formValues(form);
      run(ev.submitter,async()=>{
        if(action==='save'){
          await write('save',{...data,draftReceipt});
          done('已保存到私人手记','diary/read/'+row.day);
        } else if(action==='profile'){
          if(data.auto&&!d.profile.cloudAuto&&!confirm('允许从今天起，每晚把日期、风格、活泼度、心情及匿名统计发送给 DeepSeek，自动生成并保存私人手记？可随时取消。'))return;
          await post(action,{...data,rev:d.profile.rev,auto:!!data.auto,cloudAuto:!!data.auto,energy:+data.energy,hour:+data.hour});
          done('同伴设置已更新','diary');
        } else if(action==='remember'){
          await post(action,{text:data.text,consent:!!data.consent});
          done('记忆已保存',path==='box'?'':'diary/box');
        } else if(action==='letter'){
          await post(action,data);done('信已封存');
        }
      });
    };
    boxRoot.onclick=ev=>{
      const target=ev.target.closest('[data-dy]');
      if(!target||target.disabled)return;
      const [action,param]=target.dataset.dy.split(':');
      run(target,async()=>{
        if(action==='story'||action==='renew'||action==='unstory'){
          if(action==='renew'&&!confirm('重新授权读取这笔互助截至当前的脱敏事件，用当前性格覆盖上一版日记？'))return;
          if(action==='unstory'&&!confirm('移除你保存的这篇日记并撤销授权？原单、对方的日记和已保存的图片不受影响。'))return;
          await post(action==='unstory'?action:'story',{id:item.id,rev:item.rev,source:item.source,confirm:true});
          done(action==='unstory'?'已移除日记并撤销授权':'日记已收录，仅自己可见',action==='unstory'?'diary/story':'');
        } else if(action==='card'){
          if(png)download(png.name,png);
        } else if(action==='share'){
          try{await navigator.share({files:[png]})}
          catch(err){if(err.name!=='AbortError')notify('系统未开启分享，请使用一键保存分享图。')}
        } else if(action==='play'||action==='mood'){
          await write(action,action==='play'?{kind:param}:{mood:param});
          done(action==='play'?{feed:'好吃，成长值 +1！',pat:'摸摸头，成长值 +1！',read:'又读了一页，成长值 +1！'}[param]:'记住今天的心情啦');
        } else if(action==='prev'||action==='next'){
          const a=localDate(month+'-01');a.setUTCMonth(a.getUTCMonth()+(action==='next'?1:-1));
          month=a.toISOString().slice(0,7);q('.dy-calendar').outerHTML=calendar(d,month);
        } else if(action==='calendar'){
          TT.go('diary/'+(d.days.find(r=>r.day===param)?.entry?'read/'+param:'write'));
        } else if(action==='quotes'){
          if(!confirm('仅在此处查看你对私人 AI 说的最近 12 条消息？不含真人私信。选择后填入素材，可编辑。'))return;
          const {quotes}=await post('quotes',{confirm:true});
          if(!valid())return;
          if(!quotes.length){notify('还没有与私人 AI 的对话');return;}
          q('[data-quotes]').innerHTML=`<div class="dy-aside">${title('只选取你自己的话',btn('close-quotes','收起','dy-mini'))}
          ${quotes.map(item=>`<button type="button" class="dy-btn dy-quote" data-dy="quote"><small>${e(item.time)}</small><span>${e(item.text)}</span></button>`).join('')}</div>`;
        } else if(action==='quote'||action==='close-quotes'){
          if(action==='quote'){
            const field=target.form.elements.note;
            if(field.value.trim()&&!confirm('替换上方素材？已保存的日记不受影响。'))return;
            const txt=target.querySelector('span').textContent;
            if(txt.length>360)notify('已选取前 360 个字符');
            field.value=txt.slice(0,360).replace(/[\uD800-\uDBFF]$/,'');field.focus();
          }
          q('[data-quotes]').innerHTML=btn('quotes',icon('message-square-text')+' 从我的 AI 对话选一句','dy-tiny');
        } else if(action==='ai'){
          const form=target.form,{note,mood}=formValues(form);
          if(form.elements.entry.value.trim()&&!confirm('替换当前草稿？已保存的日记暂时不会改变。'))return;
          if(!confirm('允许将上方素材、心情、日期、性格类型、活泼度及匿名足迹统计发送给 DeepSeek 生成草稿？'))return;
          const stamp=q('[data-draft]'),before=JSON.stringify(formValues(form));
          stamp.textContent=' · 整理中…';
          try{
            const body={day:row.day,rev:row.rev,note,mood};
            let result=await TT.ai('diary',body);
            if(!valid())return;
            if(before!==JSON.stringify(formValues(form)))throw Error('编辑内容发生变化，已保留你的输入。');
            result=result.insight||result;
            draftReceipt=result.draftReceipt;
            form.elements.title.value=result.title;
            form.elements.entry.value=result.entry;
            stamp.textContent=' · DeepSeek AI 生成，请核对事实';
          }catch(err){stamp.textContent='';throw err;}
        } else if(action==='favorite'){
          await write(action,{favorite:!row.favorite});done(row.favorite?'已取消收藏':'已收藏');
        } else if(action==='delete'){
          if(!confirm('删除本页日记、素材及心情？独立确认的记忆和互动记录会保留。'))return;
          await write(action);done('手记已删除','diary/album');
        } else if(action==='fragment'){
          if(!q('[data-dyform=remember]'))q('article').insertAdjacentHTML('beforeend',memoryForm((row.note||row.entry).slice(0,100)));
          q('[data-dyform=remember] textarea').focus();
        } else if(action==='consent'){
          const m=d.memories.find(m=>m.id===+param);
          if(!m.consent&&!confirm('允许将这条记忆用于私人 AI 对话并发送给模型？'))return;
          await post(action,{id:+param,consent:!m.consent});done('记忆授权已更新');
        } else if(action==='forget'||action==='shred'){
          if(!confirm(action==='forget'?'确认遗忘这条记忆？':'删除这封信？删除后不可恢复。'))return;
          await post(action,{id:+param});done('已删除');
        } else if(action==='archive'){
          download('豚豚手记-'+d.today+'.json',new Blob([JSON.stringify(d.days.filter(r=>r.entry),null,2)],{type:'application/json'}));
        } else if(['TXT','PNG'].includes(action))exportPage(row,action);
      });
    };
  }
  window.Diary = {render};
})();

