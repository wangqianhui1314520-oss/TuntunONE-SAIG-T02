// 提案中的预设页面流，不接入网络、不保存输入。
(()=>{
 const el=document.createElement('dialog');
 el.className='preview-dialog';
 document.body.append(el);
 function show(title,desc,extra='',cta='',href=''){
  el.innerHTML=`<h2>${title}</h2><p>${desc}</p>${extra}<footer><button data-close>返回</button>${cta?`<button class="go">${cta}</button>`:''}</footer><div class="note">交互预览 · 不发送消息，不产生真实订单</div>`;
  el.querySelector('[data-close]').onclick=()=>el.close();
  const go=el.querySelector('.go');
  if(go)go.onclick=()=>location.href=href;
  const sync=()=>go.disabled=Boolean(el.querySelector('input:not(:checked)'));
  if(el.querySelector('input')){el.onchange=sync;sync()}
  el.showModal()
 }
 const consent=()=>show('确认本次授权','照烧鸡腿饭 · 二食堂 → 图书馆东门',`
 <label class="scope"><input type="checkbox"><span><strong>授权冻结 6 积分</strong><small>仅用于这次带饭担保。收餐后，由你确认放款。</small></span></label>
 <label class="scope"><input type="checkbox"><span><strong>仅向接单人告知交接点</strong><small>本次在图书馆东门交接。不分享手机号、宿舍门牌和实时定位。</small></span></label>`,'预览配送进度','c.html');
 const samples={'首页':'a.html','全部服务':'a.html','我的订单':'c.html','互助大厅':'a.html#discover','接单大厅':'a.html#discover','豚豚日记':'a.html#16','消息':'a.html#messages','接单':'a.html#discover','我的':'a.html#profile','菜单':'a.html','去评价':'a.html#14','去确认':'a.html#13','再来一单':'a.html#11','发互助':'a.html','发起互助':'a.html','上周的互助日记':'a.html#16','帮我看看接单邀请':'a.html#15','豚豚 AI':'b.html'};
 document.addEventListener('click',e=>{
  const btn=e.target.closest('button');
  if(!btn||btn.closest('dialog')||btn.hasAttribute('data-fill'))return;
  const label=btn.getAttribute('aria-label')||btn.textContent.trim();
  const dest=samples[label];
  if(dest) location.href=dest;
  else if(label.includes('去授权'))consent();
  else if(label==='订单详情') show('照烧鸡腿饭','二食堂 → 图书馆东门 · 预计 12:30 送达。阿禾已取餐，6 积分处于担保冻结状态。','','查看积分','a.html#13');
  else if(label==='联系阿禾') show('联系阿禾','可通过站内消息沟通，无需交换手机号。','','查看消息','a.html#messages');
  else if(['历史记录','新对话','发送','智能助手'].includes(label)) show('豚豚助手','本次预览使用预设的带饭示例。你可以修改输入框内容，或打开任务卡查看授权流程。');
  else if(['我接的','查看我接的单'].includes(label))show('我接的','今天还没有接单。','','去接单大厅','a.html#discover');
  else if(btn.closest('.ai'))location.href='b.html';
 });
 if(location.hash==='#consent')consent();
})();

