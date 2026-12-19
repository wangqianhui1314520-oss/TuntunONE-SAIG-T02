const $=s=>document.querySelector(s);
const i=(key,size=20)=>`<svg class="ico" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${TTicons[key]}</svg>`;
const pet=`<img src="assets/tuntun.svg" alt="">`;
const photos=[['照烧鸡腿饭','二食堂',45,6,'rice'],['冰拿铁','校园咖啡店',30,5,'coffee'],['代取快递','菜鸟驿站',40,6,'parcel'],['牛肉面','一食堂',35,6,'noodles']];
const types=['顺路带饭','隐私守护','积分账本','互助信用','智能匹配','豚豚日记'];
const short=['带饭','隐私','积分','信用','匹配','日记'];
const action=(label,key,ex='')=>`<button class="action ${ex}" data-act="${key}">${label}</button>`;
const title=(label,more='',url='#')=>`<div class="line heading"><h2>${label}</h2>${more?`<a href="${url}">${more}${i('chevron-right',16)}</a>`:''}</div>`;
const hues=[['#ffac40','#ff5718'],['#54c2ff','#2664e2'],['#ffdb59','#f58d0e'],['#60e2c8','#0ba883'],['#ae99ff','#6155ed'],['#ff99b7','#f04a76']];
let serial=0;
function stamp(n){
 const [light,dark]=hues[n],id='art'+(++serial),fill=`fill="url(#${id})"`;
 const art=[
 `<path d="M11 33C12 20 21 11 35 11s23 9 24 22z" fill="#ffe4aa"/><path d="M10 33h49c0 11-7 20-15 22v3H25v-3c-10-4-14-13-15-22z" ${fill}/><rect x="7" y="30" width="55" height="7" rx="3.5" fill="#ff8030"/><path d="M21 24c1-4 6-8 12-8" stroke="#fff" stroke-width="5" stroke-linecap="round"/><path d="M42 26 53 5M49 27 62 10" stroke="#91451e" stroke-width="4.5" stroke-linecap="round"/><path d="M18 40q2 7 8 9" stroke="#ffce94" stroke-width="4" stroke-linecap="round" fill="none"/>`,
 `<path d="m33 4 23 9q3 1 3 5v11q-1 19-26 31Q9 49 9 30V18q0-4 3-5z" ${fill}/><path d="m33 8 2 48Q13 46 13 28V16z" fill="white" opacity=".14"/><path d="M22 31l8 8 14-17" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>`,
 `<rect x="6" y="14" width="47" height="42" rx="9" fill="#e48904" transform="rotate(-9 6 14)"/><rect x="7" y="14" width="50" height="40" rx="9" fill="#ffeb9b" transform="rotate(-5 7 14)"/><rect x="6" y="17" width="54" height="40" rx="9" ${fill}/><path d="M13 22h21" stroke="#ffec98" stroke-width="3" stroke-linecap="round"/><rect x="38" y="29" width="24" height="15" rx="6" fill="#fff5da"/><circle cx="46" cy="36.5" r="3.2" fill="#e68f13"/>`,
 `<path d="m17 36-6 22 10-2 6 7 8-18 7 18 6-7 10 2-8-22" fill="#159c84"/><circle cx="34" cy="27" r="24" ${fill}/><circle cx="34" cy="27" r="19.5" fill="none" stroke="white" opacity=".45" stroke-width="2"/><path d="m34 12 4.8 9.4 10 1.5-7.4 7.1 1.9 10.3-9.3-4.9-9.1 4.9 1.7-10.3-7.4-7.1 10-1.5z" fill="white"/>`,
 `<path d="M9 16 26 9l14 7 16-6 1 38-17 7-15-7-16 7z" fill="#d7ceff"/><path d="M25 10v38l15 7V16z" fill="#bfb2fe"/><path d="M7 45h35q13 2 15-10" fill="none" stroke="#8272ed" stroke-width="4" stroke-linecap="round" stroke-dasharray="3 7"/><path d="M18 21a17 17 0 1 1 34 0q0 13-17 27-17-16-17-27" ${fill}/><circle cx="35" cy="21" r="7.5" fill="white"/>`,
 `<rect x="10" y="7" width="45" height="52" rx="8" fill="#c74779"/><rect x="14" y="8" width="43" height="48" rx="7" fill="#ffe1ec"/><rect x="11" y="4" width="45" height="48" rx="8" ${fill}/><path d="m21 6 0 44" stroke="white" opacity=".45" stroke-width="2.5"/><path d="M38 24c-7-10-18 3 0 13 18-10 7-23 0-13" fill="white"/><path d="M42 51h8v12l-4-3-4 3z" fill="#ed5683"/>`
 ][n];
 return `<svg class="stamp" viewBox="0 0 68 67" aria-hidden="true"><defs><linearGradient id="${id}" x1=".3" y1="0" x2=".65" y2="1"><stop stop-color="${light}"/><stop offset="1" stop-color="${dark}"/></linearGradient></defs>${art}</svg>`
}
const moduleLinks=()=>types.map((x,n)=>`<a class="module" href="#${n+11}">${stamp(n)}<span>${x}</span><em>${short[n]}</em></a>`).join('');
const avatar=(name,idx=0)=>`<span class="avatar av${idx}">${name.slice(-1)}</span>`;
const header=(id)=>`<header class="top"><div class="limit">
 <a href="#home" class="brand">${pet}豚豚<small>ONE</small></a>
 <nav>${[['home','首页'],['discover','接单大厅'],['orders','我的订单'],['messages','消息']].map(([k,t])=>`<a class="${id===k?'on':''}" href="${k==='orders'?'c.html':'#'+k}">${t}</a>`).join('')}</nav>
 <a class="loc" href="#place">${i('map-pin',17)}图书馆东门${i('chevron-down',15)}</a>
 <button class="ai small" data-act="ai">${i('sparkles',16)}问豚豚</button>
 <a href="#profile" class="user">${avatar('小满')}<b>小满</b>${i('chevron-down',15)}</a>
 </div></header>`;
const bottom=(id)=>`<nav class="bottom">${[['home','house','首页'],['orders','receipt-text','订单'],['ai','',''],['messages','message-circle','消息'],['profile','circle-user-round','我的']].map(([k,ic,t])=>k==='ai'?`<button aria-label="问豚豚" data-act="ai">${pet}<b>AI</b></button>`:`<a class="${id===k?'on':''}" href="${k==='orders'?'c.html':'#'+k}">${i(ic,22)}${t}</a>`).join('')}</nav>`;
const picture=k=>`<div class="pic ${k}"></div>`;
const rec=()=>`<section class="reco">${title('常用互助','查看全部','#11')}<div class="items">${photos.map(([name,from,t,pt,k],idx)=>`<a class="item" href="#11" data-item="${idx}">${picture(k)}<div class="caption"><b>${name}</b><small>${from} <span>·</span> ${t} 分钟</small><div class="line"><strong>${pt}<em> 积分</em></strong><span class="plus">${i('plus',18)}</span></div></div></a>`).join('')}</div></section>`;
const order=()=>`<section class="order">${title('进行中','全部订单','c.html')}<a href="c.html" class="box live"><div class="line">${picture('rice')}<div><b>照烧鸡腿饭</b><small>二食堂 → 图书馆东门</small></div><span class="chip">配送中</span></div>
<div class="timeline"><span></span><span></span><span>${i('bike',18)}</span><span></span></div><div class="states"><em>已接单</em><em>已取餐</em><em>配送中</em><em>待收货</em></div>
<div class="line eta"><small>预计 <strong>12:30</strong> 送达</small><b>查看进度${i('chevron-right',15)}</b></div></a></section>`;
function home(){
 return `<div class="home">
 <section class="hero"><div class="stripe"></div><img class="rider" src="assets/rider.png" alt="">
 <div class="hero-inner"><div class="hi">${i('sun',19)} 中午好，小满</div>
 <h1><em>今天</em>需要<span>帮什么忙</span>？</h1>
 <form class="search">${i('sparkles',21)}<input aria-label="描述需求" placeholder="帮我从二食堂带份鸡腿饭…" autocomplete="off"><button type="submit">生成任务卡 ${i('arrow-right',17)}</button></form>
 <div class="suggest">试试 <a href="#11" data-item="2">代取快递</a><a href="#11" data-item="1">带杯咖啡</a><a href="#11" data-item="3">带份午饭</a></div></div></section>
 <div class="shelf">${moduleLinks()}</div>
 <div class="dashboard">${rec()}${order()}</div>
 </div>`;
}
const back=(id,t)=>`<div class="pagehead"><a href="#home" aria-label="返回首页">${i('chevron-left',23)}</a><h1>${t}</h1><button class="mini-ai" data-act="ai" aria-label="问豚豚">${pet}</button></div>`;
const tile=(ic,txt,detail,act='chevron-right',c='')=>`<div class="tile"><i class="spot ${c}">${i(ic,20)}</i><div><b>${txt}</b><small>${detail}</small></div>${typeof act==='string'&&act.includes('<')?act:i(act,17)}</div>`;
const person=(name,description,index,extra)=>`<div class="candidate">${avatar(name,index)}<div><b>${name}</b><small>${description}</small></div>${extra}</div>`;
let selected=0;
function meal(){
 const [name,from,min,fee,k]=photos[selected];
 return `<div class="meal feature">
 <div class="line picking"><span>${i('map-pin',19)} 送到 <b>图书馆东门</b></span>${i('chevron-right',17)}</div>
 <div class="mealpic">${picture(k)}</div>
 <div class="box mealbody"><div class="line"><h2>${name}</h2><strong>${fee}<em> 积分</em></strong></div><p>${from}代取 · 已自行下单，不含餐费</p>
 <div class="divider"></div>
 <div class="route-row"><label><i class="pt"></i>取餐点</label><b>${from}</b>${i('chevron-right',15)}</div>
 <div class="route-row"><label><i class="pt end"></i>交接点</label><b>图书馆东门</b>${i('chevron-right',15)}</div>
 <div class="route-row"><label>${i('clock',16)}期望送达</label><b>${min} 分钟内</b>${i('chevron-right',15)}</div>
 </div><div class="tip">${i('shield-check',16)} 确认任务卡前不会冻结积分</div>
 ${action('下一步 · 核对任务卡','review')}</div>`
}
function privacy(){
 return `<div class="feature">
 <div class="blueblock banner"><div><h2>隐私保护已开启</h2><p>敏感资料默认不公开</p></div>${stamp(1)}</div>
 <div class="box section">
 ${title('谁可以看到我的资料')}
 ${[['heart','兴趣爱好','公开','green'],['house','居住楼栋','每次询问','blue'],['map-pin','实时位置','不公开','gray']].map(([ic,t,v,cl])=>`<div class="policy">${i(ic,19)}<b>${t}</b><button data-act="mode" class="${cl}">${v}${i('chevron-down',15)}</button></div>`).join('')}
 <div class="footnote">${i('lock-keyhole',15)} 手机号、微信号等敏感资料始终保密</div>
 </div>
 <div class="box section request">${title('待我确认')}${person('阿禾','申请查看你的楼栋 · 仅本次',1,`<span class="tiny">刚刚</span>`)}
 <div class="choices">${action('拒绝','no','pale') +action('查看申请','consent','azure')}</div></div>
 </div>`;
}
const transactions=[['shield-check','照烧鸡腿饭','担保冻结 · 今天 11:48','−6','blue'],['package-check','代取快递','互助收入 · 昨天 18:20','+8','mint'],['coffee','冰拿铁','确认放款 · 昨天 14:32','−5','lemon'],['rotate-ccw','打印讲义','撤单退回 · 周一 09:12','+4','lilac']];
function wallet(){
 return `<div class="feature">
 <div class="balance"><div class="line">可用积分 ${i('eye',18)}</div><strong>94</strong>
 <div class="balance2"><span>担保冻结 <b>6</b></span><span>今日剩余额度 <b>94</b></span></div></div>
 <div class="box quickwallet"><button data-act="limits">${i('sliders-horizontal')}额度设置</button><a href="c.html">${i('shield-check')}担保订单</a></div>
 <div class="box section transaction">${title('近期明细','全部','#13')}${transactions.map(([ic,n,t,v,c])=>tile(ic,n,t,`<strong class="${v.startsWith('+')?'pos':''}">${v}</strong>`,c)).join('')}</div>
 </div>`
}
function credit(){
 return `<div class="feature">
 <div class="creditTop"><div class="dial"><div><b>92</b><small>信用优秀</small></div></div><div><h2>值得信赖</h2><p>本周信用分 <b>+3</b></p><a href="#rules">查看计分规则 ${i('chevron-right',14)}</a></div></div>
 <div class="box section rating">${title('待评价')}${person('阿禾','顺路带饭 · 已完成',1,`<span class="tiny">今天</span>`)}
 <p>这次互助感觉怎么样？</p><div class="stars">${[1,2,3,4,5].map(n=>`<button data-star="${n}" aria-label="${n}星">${i('star',30)}</button>`).join('')}</div>
 ${action('去填写评价','rate','teal')}<div class="tip blind">${i('lock',14)} 双方都提交后，才能看到彼此的评价</div></div>
 <div class="box minirows">${tile('chart-line','分数变化','查看每次加分与扣分','chevron-right','mint')+tile('messages-square','互评与申诉','查看已公开的评价','chevron-right','blue')}</div>
 </div>`
}
function matching(){
 return `<div class="feature">
 <div class="box match-req">${picture('parcel')}<div><b>代取快递</b><small>菜鸟驿站 → 图书馆东门</small></div><strong>6 积分</strong></div>
 <div class="line matchhead"><h2>推荐 3 位同学</h2><span class="tiny">按顺路程度排序</span></div>
 ${[['阿禾','绕路 120 米 · 预计 18 分钟','96',1],['圆栗','绕路 260 米 · 预计 22 分钟','93',2],['小屿','绕路 410 米 · 预计 29 分钟','91',3]].map(([n,d,sc,c],idx)=>`<button class="box opt ${idx===0?'chosen':''}" data-person="${idx}">${person(n,d,c,`<span class="pick">${i('check',14)}</span>`)}<div class="attrs"><em>信用 ${sc}</em>${idx===0?'<em>最顺路</em>':''}<span>可邀请</span></div></button>`).join('')}
 <div class="tip">${i('info',15)} 双方确认后，才会生成正式订单</div>
 ${action('核对邀请对象','invite','violet')}</div>`
}
function journal(){
 return `<div class="feature">
 <div class="journal-top"><div><span>12 月 18 日 · 星期五</span><h2>今天，过得怎么样？</h2></div><div class="bubblepet">${pet}<b>♥</b></div></div>
 <div class="moods">${['开心','期待','平静','疲惫','低落'].map((t,n)=>`<button data-mood="${n}" class="${n===0?'chosen':''}"><span><i></i><i></i><b></b></span>${t}</button>`).join('')}</div>
 <button class="box voice line" data-act="voice"><span>${i('sparkles',17)} 豚豚的写作风格</span><b id="tone">温柔 ${i('chevron-down',15)}</b></button>
 <div class="box journal"><div class="line"><strong>午间的小确幸</strong>${i('pen-line',18)}</div><p>今天在图书馆复习，阿禾顺路带来了一份热乎乎的鸡腿饭。</p><p>在有点忙的一天里，也有人记得我的午饭。下次路过驿站，我也想顺手帮个忙。</p><div class="line"><small>${i('lock',14)} 仅自己可见</small><span>草稿</span></div></div>
 ${action('编辑今日日记','edit','pink')}<div class="memory"><a href="#16">${i('book-open',18)}日记本</a><a href="#16">${i('archive',18)}记忆盒</a></div>
 </div>`;
}
const modules=[meal,privacy,wallet,credit,matching,journal];
function modulepage(id){
 const n=Number(id)-11;
 return `<div class="modulepage n${n}"><aside><h3>校园服务</h3>${moduleLinks()}</aside><section class="detail">${back(id,types[n])}${modules[n]()}</section><section class="askbox box"><div class="asktop">${pet}<b>豚豚助手</b></div><div class="askbody"><p>${['核对一下取送点和时间。发布后才会冻结跑腿积分。','你设置了实时位置不公开。只有你同意，楼栋信息才会给这次的申请人看。','你有 6 积分用于鸡腿饭订单担保。收到餐后，还需要你确认放款。','这周一共加了 3 分，来自按时履约和收到的好评。','阿禾只需绕路 120 米，预计 18 分钟可以送达。','想记录今天的小事吗？可以先写几句，再由我整理成草稿。'][n]}</p><button data-act="ai">继续提问 ${i('arrow-right',16)}</button></div></section></div>`
}
function paint(){
 const hash=location.hash.slice(1)||'home',num=+hash;
 const detail=num>=11&&num<=16;
 $('#app').innerHTML=(detail?'<div class="isdetail">':'<div>')+header(hash)+`<main class="limit">${detail?modulepage(hash):home()}</main>`+bottom(hash)+'</div>';
 if(!detail&&hash!=='home')popup(hash);
 window.scrollTo(0,0)
}
function popup(k){
 const p=$('#layer'),v={messages:['消息','阿禾 · 已经取到饭啦，正在去图书馆的路上。'],profile:['小满','可用积分 94 · 互助信用 92'],place:['交接点','图书馆东门 · 公共交接点'],orders:['我的订单','照烧鸡腿饭 · 配送中 · 预计 12:30 送达'],discover:['接单大厅','菜鸟驿站 → 图书馆东门 · 6 积分'],rules:['信用规则','完成互助与按时送达可获得信用分。'],review:['核对任务卡',photos[selected][0]+' · '+photos[selected][1]+' → 图书馆东门'],no:['拒绝本次申请','该申请人将不会看到本次申请的楼栋资料。'],consent:['申请详情','阿禾申请查看居住楼栋，仅本次有效。'],invite:['邀请预览','只向' + ($('.opt.chosen .candidate b')?.textContent||'选中的同学') + '发送本次互助邀请。'],limits:['额度设置','单笔 50 积分 · 每日 100 积分'],rate:['互助评价','服务态度 · 准时程度 · 沟通 · 履约质量'],edit:['编辑日记','草稿只对自己可见。']}[k];
 if(!v)return;
 p.innerHTML=`<form method="dialog"><h2>${v[0]}</h2><p>${v[1]}</p><button class="action">返回预览</button></form>`;
 p.showModal();
}
document.addEventListener('click',e=>{
 const a=e.target.closest('[data-act],[data-item],[data-star],[data-mood],[data-person]');
 if(!a)return;
 const {act,item,star,mood,person}=a.dataset;
 if(item!==undefined)selected=+item;
 if(act==='review' && selected===0)return location.href='b.html';
 if(act==='ai')return location.href='b.html';
 if(act==='voice'){const t=$('#tone'),m=['温柔','元气','理性','幽默','学霸'];t.innerHTML=m[(m.indexOf(t.textContent.trim())+1)%m.length]+' '+i('chevron-down',15);return}
 if(act==='mode'){const x=['公开','每次询问','不公开'];let p=(x.indexOf(a.textContent)+1)%3;if(a.closest('.policy').querySelector('b').textContent!=='兴趣爱好'&&!p)p=1;a.innerHTML=x[p]+i('chevron-down',15);a.className=['green','blue','gray'][p];return}
 if(act)return popup(act);
 if(star)document.querySelectorAll('[data-star]').forEach(el=>el.classList.toggle('off',+el.dataset.star>+star));
 if(person!==undefined||mood!==undefined){a.parentNode.querySelectorAll('.chosen').forEach(el=>el.classList.remove('chosen'));a.classList.add('chosen')}
});
$('#layer').onclose=()=>{if(!isFinite(+location.hash.slice(1)))location.hash='home'};
document.addEventListener('submit',e=>{if(e.target.matches('.search')){e.preventDefault();location.href='b.html'}});
window.addEventListener('hashchange',paint);paint();

