'use strict';
(() => {
  const d=JSON.parse(document.getElementById('knowledge').textContent);
  const $=id=>document.getElementById(id);
  const id=r=>`${r.id}.v${r.revision}`;
  const by=new Map(d.records.map(r=>[id(r),r]));
  const rows=d.latest.map(k=>by.get(k)).filter(Boolean);
  const current=new Map(rows.map(r=>[r.id,r]));
  const typeLabels={source:'一次・二次情報',claim:'検証可能な主張',event:'出来事',entity:'語彙',relation:'関係',candidate:'未確定語彙',insight:'考察',hypothesis:'仮説',figure:'図解',product:'レポート'};
  const entityLabels={organization:'企業・組織',person:'キーパーソン',technology:'技術',concept:'概念',model:'AIモデル',product:'製品',dataset:'データセット',benchmark:'ベンチマーク',standard:'規格',industry:'産業','use-case':'用途'};
  const profiles={'daily-standard':'標準版',brief:'時短 / Brief',academy:'初心者 / Academy',research:'研究 / Research',executive:'予算責任者 / Executive',business:'事業 / Business',champion:'推進者',governance:'統制',partner:'協業',decision:'意思決定'};
  const statusLabels={draft:'未承認',approved:'承認済み',verified:'出典照合済み',established:'確立',candidate:'候補',proposed:'仮説提案',testing:'検証中',supported:'支持',refuted:'反証',dormant:'休眠',reviewed:'レビュー済み',disputed:'要再確認',retracted:'撤回',corrected:'訂正',deprecated:'旧称・廃止',merged:'統合済み',rejected:'棄却',retired:'廃止',withdrawn:'取り下げ',resolved:'解決済み'};
  const relLabels={developed_by:'開発主体',employed_by:'所属',uses:'利用',based_on:'基盤',evaluated_on:'評価対象',competes_with:'競合',partners_with:'協業',invested_in:'投資',acquired:'買収',supersedes:'後継',specializes:'特化',applicable_to:'適用',related_to:'関連'};
  const groups=d.presentation.navigation;
  const views=groups.flatMap(g=>g.views);
  const viewLabels=new Map(views.map(v=>[v.id,v.label]));
  viewLabels.set('search','検索結果');
  const validViews=new Set(viewLabels.keys());
  const navButtons=new Map();
  const atlasGroups=d.presentation.atlas_groups;
  const atlasTypes=new Map(atlasGroups.flatMap(g=>g.types.map(t=>[t,g])));
  const descriptions={today:'最近の出来事から、理解・検証・判断へ。',reports:'読者別の編集物を、期間とプロファイルで探索する。',timeline:'発生日を優先し、不明の場合は発表日を表示する。記録日とは区別する。',lexicon:'正式名称・別名・定義を探索し、個別の根拠と関連知識を辿る。',players:'企業・研究機関・キーパーソンの記録を探索する。所属や協業は出典と有効期間を確認する。',atlas:'登録済みの関係から、選択した語彙の近傍を探索する。位置や距離は関係の強さを示さない。',radar:'カテゴリ別の登録語彙数と出来事の分布。市場規模・技術成熟度・優劣の評価ではない。',figures:'意味構造と出典に戻れる、再利用可能な図解ライブラリ。',business:'事業仮説・考察・判断資料。実案件、社内予算、協業合意ではない。',evidence:'事実の出典・評価条件・記録の版を確認する。',search:'表示を許可されたレコードの名称・別名・本文を横断検索する。'};
  const typeOrder=['product','event','entity','figure','insight','hypothesis','claim','source','relation','candidate'];
  const norm=s=>String(s??'').normalize('NFKC').toLocaleLowerCase('ja-JP');
  const title=r=>r.canonical_name||r.title;
  const date=r=>r.type==='event'?(r.occurred_on||r.published_on||''):r.type==='product'?r.period.end:r.published_on||r.recorded_at?.slice(0,10)||'';
  const sortRecent=(a,b)=>date(b).localeCompare(date(a))||title(a).localeCompare(title(b),'ja');
  const refsOf=obj=>{const out=new Set();function visit(v){if(!v||typeof v!=='object')return;if(!Array.isArray(v)&&Object.keys(v).length===2&&typeof v.id==='string'&&Number.isInteger(v.revision)){const k=id(v);if(by.has(k))out.add(k);return;}Object.values(v).forEach(visit);}visit(obj);return [...out];};
  const direct=new Map(d.records.map(r=>[id(r),refsOf(r)]));
  const reverse=new Map(); for(const r of rows) for(const k of direct.get(id(r))||[]){if(!reverse.has(k))reverse.set(k,[]);reverse.get(k).push(r);}
  const textIndex=new Map(rows.map(r=>[id(r),norm([r.title,r.canonical_name,r.name_ja,...(r.aliases||[]),r.definition,r.statement,r.summary,r.interpretation,r.raw_term,r.publisher,r.url,r.message,r.caption,r.conditions,r.profile,r.entity_type,r.event_kind,...(r.categories||[]),...(r.sections||[]).flatMap(s=>[s.heading,...s.blocks.map(b=>b.text)])].filter(Boolean).join('\n'))]));
  const e=(tag,cls,txt)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(txt!==undefined&&txt!==null)x.textContent=String(txt);return x;};
  const add=(p,...children)=>{children.flat().filter(Boolean).forEach(c=>p.append(c));return p;};
  const button=(text,fn,cls='action')=>{const b=e('button',cls,text);b.type='button';b.addEventListener('click',fn);return b;};
  const tag=s=>e('span','tag',s);
  const tags=(...ss)=>add(e('div','tags'),ss.filter(Boolean).map(tag));
  const status=r=>statusLabels[r.status]||r.status;
  const describe=r=>r.definition||r.summary||r.statement||r.interpretation||r.message||r.raw_term||r.publisher||r.sections?.[0]?.blocks?.[0]?.text||'';
  const short=(s,n=124)=>String(s||'').length>n?String(s).slice(0,n)+'…':String(s||'');
  const heading=(name,desc)=>add(e('div','heading'),e('h1','',name),e('p','',desc));
  const panel=(name,...parts)=>add(e('section','panel'),e('h2','',name),parts);
  const empty=(msg='該当する記録がありません。')=>e('div','empty',msg);
  const svg=(tag,attrs={})=>{const x=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))x.setAttribute(k,String(v));return x;};
  function route(v,record='',center='',inspect=''){
    const q=new URLSearchParams({view:v});
    if(record)q.set('record',record);
    if(center)q.set('center',center);
    if(inspect)q.set('inspect',inspect);
    return '#'+q.toString();
  }
  function parse(){
    const p=new URLSearchParams(location.hash.slice(1));
    const record=by.has(p.get('record'))?p.get('record'):'';
    const candidate=by.get(p.get('inspect'));
    const inspect=by.get(record)?.type==='product'&&candidate&&candidate.type!=='product'?id(candidate):'';
    return {view:validViews.has(p.get('view'))?p.get('view'):'today',record,center:p.get('center')||'',inspect};
  }
  let state=parse(), filter={a:'',b:''},page=1,query='';
  let lastView=state.view, searchOrigin=state.view==='search'?'today':state.view, nextFilter=null, focusHeading=false;
  let listDensity='standard', readerReturn=null, inspectorTrigger=null;
  function readerProduct(s=state){
    const r=by.get(s.record);return r?.type==='product'?r:null;
  }
  function go(view,record='',center='',initialFilter=null,inspect=''){
    nextFilter=initialFilter;
    const hash=route(view,record,center,inspect);
    if(location.hash!==hash)location.hash=hash;else sync();
  }
  function select(r){
    if(readerProduct()&&r.type!=='product'){
      const target=document.activeElement;
      if(target&&$('content').contains(target))inspectorTrigger=target;
      go(state.view,state.record,state.center,null,id(r));
    }else go(state.view,id(r),state.center);
  }
  function closeInspector(){go(state.view,state.record,state.center);}
  function closeReader(){go(state.view,'',state.center);}
  function openAtlas(r){go('atlas','',r.id);}
  function goFiltered(view,a='',b=''){go(view,'','',{a,b});}
  function focusContent(){
    const h=$('content').querySelector('h1');
    if(h){h.tabIndex=-1;h.focus({preventScroll:true});}
  }
  function focusDetail(){
    const h=$('detail').querySelector('h2');
    if(h){h.tabIndex=-1;h.focus({preventScroll:true});}
  }
  function sync(){
    const previous=state;state=parse();
    const wasReader=readerProduct(previous), isReader=readerProduct();
    if(!wasReader&&isReader)readerReturn={view:previous.view,scroll:window.scrollY};
    if(lastView!==state.view){filter={a:'',b:''};page=1;lastView=state.view;}
    if(nextFilter){filter=nextFilter;nextFilter=null;page=1;}
    // Opening a citation must not reconstruct or scroll the article.
    const sameArticle=wasReader&&isReader&&previous.record===state.record&&previous.view===state.view;
    if(sameArticle){
      renderDetail();
      if(state.inspect&&state.inspect!==previous.inspect)focusDetail();
      else if(previous.inspect&&!state.inspect){
        if(inspectorTrigger?.isConnected)inspectorTrigger.focus({preventScroll:true});
        else focusContent();
        inspectorTrigger=null;
      }
    }else{
      render();
      if(isReader){
        window.scrollTo(0,0);focusContent();
        if(state.inspect)focusDetail();
      }else if(state.record&&state.record!==previous.record){
        focusDetail();
        if(window.innerWidth<=860)$('detail').scrollIntoView({block:'start'});
      }else if(focusHeading||previous.record&&!state.record){
        focusContent();
      }
      if(wasReader&&!isReader){
        if(!state.record&&readerReturn?.view===state.view)window.scrollTo(0,readerReturn.scroll);
        else window.scrollTo(0,0);
        readerReturn=null;inspectorTrigger=null;
      }else if(focusHeading&&previous.view!==state.view)window.scrollTo(0,0);
    }
    focusHeading=false;
  }
  function setMenu(open){
    $('nav').dataset.open=String(open);
    $('nav-toggle').setAttribute('aria-expanded',String(open));
  }
  function nav(){
    if(!navButtons.size){
      for(const group of groups){
        const section=e('section','nav-group');
        const label=e('h2','nav-label',group.label);
        label.id='nav-group-'+group.id;
        section.setAttribute('aria-labelledby',label.id);
        section.append(label);
        for(const v of group.views){
          const b=button(v.label,()=>{
            query='';$('search').value='';searchOrigin=v.id;
            setMenu(false);focusHeading=true;go(v.id);
          },'nav-item');
          b.dataset.view=v.id;
          navButtons.set(v.id,b);section.append(b);
        }
        $('nav').append(section);
      }
    }
    for(const [v,b] of navButtons){
      if(state.view===v)b.setAttribute('aria-current','page');
      else b.removeAttribute('aria-current');
    }
  }
  function dropdown(label,opts,value,fn){const l=e('label','',label);const s=e('select');s.setAttribute('aria-label',label);s.append(e('option','','すべて'));s.options[0].value='';opts.forEach(([k,v])=>{const o=e('option','',v);o.value=k;s.append(o);});s.value=value;s.addEventListener('change',()=>fn(s.value));l.append(s);return l;}
  const pair=(s)=>[s,s];
  function setFilter(k,v){filter[k]=v;page=1;renderContent();}
  function filters(a,b,count){const f=e('div','filterbar');if(a)f.append(dropdown(a[0],a[1],filter.a,v=>setFilter('a',v)));if(b)f.append(dropdown(b[0],b[1],filter.b,v=>setFilter('b',v)));const label=e('span','count',`${count.toLocaleString('ja-JP')} 件`);label.setAttribute('role','status');f.append(label);return f;}
  function row(r,brief){const v=e('div','list-row');const box=e('div');box.append(button(title(r),()=>select(r),'row-title'));const text=brief===undefined?describe(r):brief;if(text)box.append(e('p','',short(text,150)));box.append(tags(typeLabels[r.type]||r.type,r.entity_type?entityLabels[r.entity_type]:r.profile?profiles[r.profile]:null,status(r),date(r)));return add(v,box,e('span','arrow','›'));}
  function figImage(r){const f=d.figures[id(r)];if(!f)return null;const img=e('img');img.src=f.svg;img.alt=r.message||r.title;img.loading='lazy';return img;}
  function card(r){const p=e('article','card');if(r.type==='figure'){const img=figImage(r);if(img)p.append(add(e('figure'),img));}p.append(e('div','eyebrow',r.profile?profiles[r.profile]:typeLabels[r.type]),button(title(r),()=>select(r),''));if(describe(r))p.append(e('p','',short(describe(r),120)));p.append(tags(status(r),date(r)));return p;}
  function paged(list,kind='rows',group=null){const wrap=e('div','panel');if(!list.length)return empty();const size=kind==='cards'?18:30;const max=Math.ceil(list.length/size);page=Math.min(page,max);const part=list.slice((page-1)*size,page*size);const body=e('div',kind);let prev=null;for(const r of part){if(group){const g=group(r);if(g!==prev){body.append(e('div','timeline-group',g));prev=g;}}body.append(kind==='cards'?card(r):row(r));}wrap.append(body);if(max>1){const prev=button('前へ',()=>{page--;renderContent();});prev.disabled=page===1;const next=button('次へ',()=>{page++;renderContent();});next.disabled=page===max;wrap.append(add(e('div','pager'),prev,e('span','muted',`${page} / ${max} ページ`),next));}return wrap;}
  const events=rows.filter(r=>r.type==='event').sort(sortRecent),products=rows.filter(r=>r.type==='product').sort(sortRecent),entities=rows.filter(r=>r.type==='entity'),relations=rows.filter(r=>r.type==='relation');
  const months=[...new Set([...events,...products].map(r=>date(r).slice(0,7)).filter(Boolean))].sort().reverse();
  const monthOpts=months.map(pair);
  function monthChart(){const chart=e('div','month-chart');const counts=new Map();for(const r of events){const m=date(r).slice(0,7);if(m)counts.set(m,(counts.get(m)||0)+1);}const known=[...counts.keys()].sort();if(!known.length)return empty('期間内の出来事はありません。');const end=known.at(-1),year=Number(end.slice(0,4)),month=Number(end.slice(5,7));const vals=[];for(let i=11;i>=0;i--){const dt=new Date(Date.UTC(year,month-1-i,1));const k=dt.toISOString().slice(0,7);vals.push([k,counts.get(k)||0]);}const max=Math.max(1,...vals.map(x=>x[1]));for(const [m,v] of vals){const b=button('',()=>{goFiltered('timeline',m);},'');b.setAttribute('aria-label',`${m} ${v}件の出来事`);const g=svg('svg',{viewBox:'0 0 30 104',preserveAspectRatio:'none','aria-hidden':'true'});g.append(svg('rect',{x:3,y:0,width:24,height:104,rx:2,fill:'var(--color-pale-slate)'}),svg('rect',{x:3,y:104-104*v/max,width:24,height:104*v/max,rx:2,fill:'var(--ui-primary)'}));b.append(g,e('strong','',v),e('small','',`${Number(m.slice(5))}月`));chart.append(b);}return chart;}
  function metrics(){return add(e('div','metrics'),[['知識レコード',d.record_count],['語彙',d.counts.entity||0],['出来事',d.counts.event||0],['レポート',d.counts.product||0]].map(([n,v])=>add(e('div','metric'),e('strong','',v.toLocaleString('ja-JP')),e('span','',n))));}
  function today(){
    const latestEvent=events[0];
    const editions=['brief','academy','research','executive','business'];
    const purpose={brief:'1分で把握',academy:'仕組みを理解',research:'研究を検証',executive:'資源配分を判断',business:'事業を探索'};
    const reading=e('div','edition-grid');
    for(const profile of editions){
      const product=products.find(r=>r.profile===profile);
      const item=e('section','edition-item');
      item.append(e('span','eyebrow',profiles[profile]),e('h3','',purpose[profile]));
      if(product){
        item.append(button(title(product),()=>go('reports',id(product)),'edition-title'),
                    e('small','',product.period.end+' · '+status(product)));
      }else{
        item.append(e('p','muted','未収録'));
      }
      item.append(button('一覧を見る',()=>goFiltered('reports',profile),'subtle-action'));
      reading.append(item);
    }
    const feature=latestEvent
      ?add(e('section','feature'),e('div','eyebrow','直近の出来事 · 発生・発表日順'),
           e('div','feature-meta',(date(latestEvent)||'日付未確認')+' · '+status(latestEvent)),
           button(title(latestEvent),()=>go('timeline',id(latestEvent)),'feature-title'),
           e('p','feature-summary',short(latestEvent.summary,260)),
           button('タイムラインを見る',()=>go('timeline'),'subtle-action'))
      :empty('閲覧可能な出来事はありません。');
    return [heading('概要',descriptions.today),feature,
            panel('目的に合わせて読む',reading),
            panel('最近の出来事',events.length>1?add(e('div','rows'),events.slice(1,5).map(r=>row(r))):empty('ほかの出来事はありません。')),
            panel('観測の記録',metrics(),monthChart(),e('p','notice-text','登録件数の分布。全ニュースの網羅率、市場規模、成長率を示すものではありません。'))];
  }
  function reportListItem(r){
    const item=e('article','report-item');
    const header=add(e('div','report-meta'),e('span','',profiles[r.profile]||r.profile),
      e('span','',r.period.start+' 〜 '+r.period.end),e('span','',status(r)));
    const open=button(title(r),()=>select(r),'report-title');
    open.dataset.record=id(r);
    item.append(header,open);
    if(listDensity!=='compact')item.append(e('p','report-excerpt',short(describe(r),180)));
    item.append(e('small','','図版 '+r.figure_refs.length+'点 · '+r.sections.length+'節'));
    return item;
  }
  function reports(){
    const list=products.filter(r=>(!filter.a||r.profile===filter.a)&&(!filter.b||r.period.end.slice(0,7)===filter.b));
    const density=e('div','density-switch');
    density.setAttribute('role','group');density.setAttribute('aria-label','一覧の表示密度');
    for(const [key,label] of [['standard','標準'],['compact','高密度']]){
      const b=button(label,()=>{listDensity=key;renderContent();$('content').querySelector('[data-density="'+key+'"]')?.focus();},'density-option');
      b.dataset.density=key;b.setAttribute('aria-pressed',String(listDensity===key));density.append(b);
    }
    const tools=add(e('div','report-tools'),filters(['読者プロファイル',Object.entries(profiles)],['終了月',monthOpts],list.length),density);
    const result=e('div','report-list');result.dataset.density=listDensity;
    const size=18,max=Math.max(1,Math.ceil(list.length/size));page=Math.min(page,max);
    for(const r of list.slice((page-1)*size,page*size))result.append(reportListItem(r));
    const body=[heading('レポート',descriptions.reports),tools,list.length?result:empty()];
    if(max>1){
      const prev=button('前へ',()=>{page--;renderContent();focusContent();});prev.disabled=page===1;
      const next=button('次へ',()=>{page++;renderContent();focusContent();});next.disabled=page===max;
      body.push(add(e('div','pager'),prev,e('span','muted',page+' / '+max+' ページ'),next));
    }
    return body;
  }
  function timeline(){const kinds=[...new Set(events.map(r=>r.event_kind))].sort().map(pair);const list=events.filter(r=>(!filter.a||date(r).slice(0,7)===filter.a)&&(!filter.b||r.event_kind===filter.b));return [heading('タイムライン',descriptions.timeline),filters(['発生・発表月',monthOpts],['出来事の種類',kinds],list.length),paged(list,'rows',r=>date(r).slice(0,7)||'日付未確認')];}
  function lexicon(players=false){const all=entities.filter(r=>!players||['organization','person'].includes(r.entity_type));const cats=[...new Set(all.flatMap(r=>r.categories||[]))].sort().map(pair);const types=Object.entries(entityLabels).filter(([k])=>!players||['organization','person'].includes(k));const list=all.filter(r=>(!filter.a||r.entity_type===filter.a)&&(!filter.b||r.categories?.includes(filter.b))).sort((a,b)=>title(a).localeCompare(title(b),'ja'));return [heading(players?'プレイヤー':'用語集',descriptions[players?'players':'lexicon']),filters(['語彙の種類',types],['技術カテゴリ',cats],list.length),paged(list,'rows')];}
  function graphFor(center){const all=relations.filter(r=>r.subject.id===center.id||r.object.id===center.id).filter(r=>by.has(id(r.subject))&&by.has(id(r.object)));const map=new Map();for(const r of all){const k=r.subject.id===center.id?id(r.object):id(r.subject);if(!map.has(k))map.set(k,[]);map.get(k).push(r);}return{all,neighbors:[...map.entries()].sort((a,b)=>b[1].length-a[1].length||a[0].localeCompare(b[0]))};}
  function drawAtlas(center,neighbors){const root=e('div','graph');const g=svg('svg',{viewBox:'0 0 760 440',role:'img','aria-label':`${title(center)} の登録済み近傍関係`});const n=neighbors.slice(0,12);const cx=380,cy=220;const pts=n.map(([k,rels],i)=>({r:by.get(k),rels,x:cx+282*Math.cos(-Math.PI/2+i*2*Math.PI/n.length),y:cy+161*Math.sin(-Math.PI/2+i*2*Math.PI/n.length)}));for(const p of pts){g.append(svg('line',{x1:cx,y1:cy,x2:p.x,y2:p.y,stroke:'var(--ui-text-secondary)','stroke-width':1.5}));}function node(r,x,y,central=false){const group=svg('g',{role:'button',tabindex:0,'aria-label':title(r)});const width=central?150:132;group.append(svg('rect',{x:x-width/2,y:y-21,width,height:42,rx:6,fill:atlasTypes.has(r.entity_type)?'var(--atlas-'+atlasTypes.get(r.entity_type).id+'-tint)':'var(--ui-surface)',stroke:atlasTypes.has(r.entity_type)?'var(--atlas-'+atlasTypes.get(r.entity_type).id+')':'var(--ui-control-border)','stroke-width':central?3:1.5}));const label=svg('text',{x,y:y-2,'text-anchor':'middle','font-weight':central?'bold':'normal'});label.textContent=short(title(r),18);const sub=svg('text',{x,y:y+12,'text-anchor':'middle','font-size':9});sub.textContent=entityLabels[r.entity_type]||r.type;group.append(label,sub);const fn=()=>central?select(r):go('atlas','',r.id);group.addEventListener('click',fn);group.addEventListener('keydown',ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();fn();}});g.append(group);}pts.forEach(p=>node(p.r,p.x,p.y));node(center,cx,cy,true);root.append(g);
    const legend=e('div','atlas-legend');
    const used=new Set([center,...pts.map(p=>p.r)].map(r=>atlasTypes.get(r.entity_type)?.id));
    for(const group of atlasGroups.filter(x=>used.has(x.id))){
      const swatch=svg('svg',{viewBox:'0 0 12 12',width:12,height:12,'aria-hidden':'true'});
      swatch.append(svg('rect',{x:1,y:1,width:10,height:10,rx:2,fill:'var(--atlas-'+group.id+'-tint)',stroke:'var(--atlas-'+group.id+')'}));
      legend.append(add(e('span','atlas-key'),swatch,e('span','',group.label)));
    }
    root.append(legend,e('p','notice-text','色は対象の型グループ、太枠は中心。位置・距離・色は関係の強さを示しません。'));
    return root;}
  function atlas(){if(!entities.length)return [heading('知識アトラス',descriptions.atlas),empty()];const degree=new Map();for(const r of relations)for(const x of [r.subject,r.object])degree.set(x.id,(degree.get(x.id)||0)+1);const sorted=entities.slice().sort((a,b)=>(degree.get(b.id)||0)-(degree.get(a.id)||0)||title(a).localeCompare(title(b),'ja'));const center=current.get(state.center)?.type==='entity'?current.get(state.center):sorted[0];const {all,neighbors}=graphFor(center);const ctrl=e('div','graph-controls');const l=e('label','','中心語彙');const s=e('select');s.setAttribute('aria-label','中心語彙');for(const r of sorted){const o=e('option','',`${title(r)} (${degree.get(r.id)||0})`);o.value=r.id;s.append(o);}s.value=center.id;s.addEventListener('change',()=>go('atlas','',s.value));l.append(s);ctrl.append(l,button('中心語彙の詳細',()=>select(center)));const list=e('div','rows atlas-list');for(const r of all){const a=by.get(id(r.subject)),b=by.get(id(r.object));const item=e('div','list-row');const content=e('div');content.append(e('small','',`${title(a)} → ${title(b)} / ${relLabels[r.relation_type]||r.relation_type}`),button(title(r),()=>select(r),'row-title'),tags(status(r),r.effective_from||'開始日未確認'));item.append(content);list.append(item);}return [heading('知識アトラス',descriptions.atlas),ctrl,drawAtlas(center,neighbors),e('p','notice-text',`近傍 ${neighbors.length} 件、関係 ${all.length} 件。図は最大12近傍、下の一覧は全件。`),all.length?list:empty('登録済みの関係がありません。')];}
  function radar(){const cats=new Map();for(const r of entities)for(const c of new Set(r.categories||[]))cats.set(c,(cats.get(c)||0)+1);const vals=[...cats].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));const max=Math.max(1,...vals.map(x=>x[1]));const bar=e('div','bars');for(const [name,count] of vals){const x=e('div','bar-row');const g=svg('svg',{viewBox:'0 0 100 14',preserveAspectRatio:'none','aria-hidden':'true'});g.append(svg('rect',{width:100,height:14,rx:2,fill:'var(--color-pale-slate)'}),svg('rect',{width:count/max*100,height:14,rx:2,fill:'var(--ui-primary)'}));x.append(button(name,()=>{goFiltered('lexicon','',name);},''),g,e('strong','',count));bar.append(x);}return [heading('観測分布',descriptions.radar),panel('技術カテゴリ別 Entity 数',vals.length?bar:empty(),e('p','notice-text','多重分類のため合計は全語彙数と一致しません。未収録の技術を低評価とは扱いません。')),panel('出来事の分布',monthChart())];}
  function figures(){const all=rows.filter(r=>r.type==='figure');const kinds=[...new Set(all.map(r=>r.figure_kind))].sort().map(pair);const ev=[...new Set(all.map(r=>r.evidence_type))].sort().map(pair);const list=all.filter(r=>(!filter.a||r.figure_kind===filter.a)&&(!filter.b||r.evidence_type===filter.b)).sort(sortRecent);return [heading('図解ライブラリ',descriptions.figures),filters(['図解の種類',kinds],['根拠の種類',ev],list.length),paged(list,'cards')];}
  function business(){const all=rows.filter(r=>['hypothesis','insight'].includes(r.type)||(r.type==='product'&&['business','executive','decision','partner','champion','governance'].includes(r.profile)));const list=all.filter(r=>!filter.a||r.type===filter.a).sort(sortRecent);return [heading('事業機会',descriptions.business),e('p','warn','公開情報から形成した仮説と提案を表示します。社内需要・検証アクセス・資本の実在は未確認です。'),filters(['知識の種類',['product','hypothesis','insight'].map(k=>[k,typeLabels[k]])],null,list.length),paged(list,'cards')];}
  function evidence(){const all=rows.filter(r=>['source','claim','candidate','relation'].includes(r.type));const list=all.filter(r=>!filter.a||r.type===filter.a).sort(sortRecent);return [heading('根拠資料',descriptions.evidence),filters(['根拠の種類',['source','claim','candidate','relation'].map(k=>[k,typeLabels[k]])],null,list.length),paged(list)];}
  function search(){const tokens=norm(query).trim().split(/\s+/).filter(Boolean);let all=tokens.length?rows.filter(r=>tokens.every(t=>textIndex.get(id(r)).includes(t))):[];const list=all.filter(r=>!filter.a||r.type===filter.a).sort((a,b)=>{const aa=norm(title(a)).includes(norm(query))?0:1,bb=norm(title(b)).includes(norm(query))?0:1;return aa-bb||typeOrder.indexOf(a.type)-typeOrder.indexOf(b.type)||sortRecent(a,b);});return [heading('検索結果',descriptions.search),filters(['知識の種類',typeOrder.map(k=>[k,typeLabels[k]])],null,list.length),tokens.length?paged(list):empty('検索語を入力してください。')];}
  const renderers={today,reports,timeline,lexicon:()=>lexicon(false),players:()=>lexicon(true),atlas,radar,figures,business,evidence,search};
  const kindLabels={fact:'事実',analysis:'考察',hypothesis:'仮説',action:'行動案',context:'背景'};
  const figureKinds={conceptual:'概念図',measured:'測定・研究評価',hypothetical:'仮説・提案'};
  function figureText(r){
    const wrap=e('details','reader-disclosure');
    wrap.append(e('summary','','数値・関係をテキストで確認'));
    if(r.figure_kind==='quantitative'){
      const table=e('table','figure-data');
      const head=e('thead');head.append(add(e('tr'),e('th','','項目'),e('th','','値（'+r.unit+'）')));table.append(head);
      const body=e('tbody');for(const x of r.data)body.append(add(e('tr'),e('th','',x.label),e('td','',String(x.value))));
      table.append(body);wrap.append(table);
    }else{
      const nodes=new Map((r.nodes||[]).map(n=>[n.id,n.label]));
      const list=e('ul','figure-relations');
      for(const n of r.nodes||[])list.append(e('li','',n.label+' · '+n.role));
      const edges=e('ul','figure-relations');
      for(const ed of r.edges||[])edges.append(e('li','',(nodes.get(ed.from)||ed.from)+' → '+(nodes.get(ed.to)||ed.to)+' · '+ed.relation+(ed.label?' / '+ed.label:'')));
      wrap.append(e('h4','','構成要素'),list,e('h4','','関係（記録された方向・型）'),edges);
    }
    return wrap;
  }
  function readerView(r){
    const article=e('article','reader-article');
    article.setAttribute('aria-labelledby','reader-title');
    const controls=add(e('div','reader-controls'),button('← 一覧に戻る',closeReader,'reader-back'),
      e('span','eyebrow',profiles[r.profile]||r.profile));
    const header=e('header','reader-header');
    const h=e('h1','reader-title',title(r));h.id='reader-title';
    const chars=r.sections.reduce((sum,s)=>sum+s.blocks.reduce((n,b)=>n+Array.from(b.text).length,0),0);
    const defaults=d.presentation.reader_defaults[r.profile];
    let budget='';
    if(defaults?.time_minutes_min)budget=defaults.time_minutes_min+'分以上';
    else if(Array.isArray(defaults?.time_minutes))budget=defaults.time_minutes.join('〜')+'分';
    else if(defaults?.time_minutes)budget=defaults.time_minutes+'分';
    const metadata=[r.period.start+' 〜 '+r.period.end,status(r),chars.toLocaleString('ja-JP')+'字'];
    if(budget)metadata.push('設計上の読了目安 '+budget);
    header.append(controls,h,add(e('div','reader-meta'),metadata.map(t=>e('span','',t))));
    if(d.stale.includes(id(r)))header.append(e('p','warn','参照先に新しい版があります。内容の再評価が必要です。'));
    if(current.get(r.id)?.revision!==r.revision)header.append(e('p','warn','このレポートは旧版です。参照時点を保持しています。'));
    article.append(header);
    const numbers=new Map();
    function reference(x){
      const k=id(x);
      if(!by.has(k))return null;
      if(!numbers.has(k))numbers.set(k,numbers.size+1);
      const b=button('['+numbers.get(k)+']',()=>select(by.get(k)),'citation-marker');
      b.setAttribute('aria-label','参照 '+numbers.get(k)+'：'+title(by.get(k))+'（'+k+'）');
      b.title=title(by.get(k));return b;
    }
    function citations(xs){
      const a=[...new Map(xs.map(x=>[id(x),x])).values()].map(reference).filter(Boolean);
      if(!a.length)return null;
      const span=e('span','citation-markers');span.setAttribute('aria-label','根拠参照');span.append(...a);return span;
    }
    const mapped=d.presentation.figure_placements[id(r)]||{};
    const figureIndex=new Map(r.figure_refs.map((x,i)=>[id(x),i+1]));
    function articleFigure(x){
      const f=by.get(id(x)),asset=d.figures[id(x)];
      if(!f||!asset)return null;
      const fig=e('figure','reader-figure');
      fig.dataset.figure=id(f);
      const cap=e('figcaption','reader-figcaption');
      cap.append(e('strong','','Fig.'+String(figureIndex.get(id(x))).padStart(2,'0')+'　'+f.title),
                 e('span','figure-evidence',figureKinds[f.evidence_type]||f.evidence_type),e('p','',f.caption));
      if(f.evaluation_conditions)cap.append(e('p','figure-condition','評価条件：'+f.evaluation_conditions));
      const refs=citations(f.refs||[]);if(refs)cap.append(refs);
      const links=e('div','reader-figure-actions');
      const a=e('a','','SVGを保存');a.href=asset.svg;a.download=id(f)+'.svg';links.append(a);
      if(asset.png){const p=e('a','','PNGを保存');p.href=asset.png;p.download=id(f)+'.png';links.append(p);}
      links.append(button('図版の詳細',()=>select(f),'subtle-action'));
      const native=e('details','reader-disclosure');
      native.append(e('summary','','原寸表示'));
      const scroll=e('div','figure-native');scroll.tabIndex=0;scroll.setAttribute('role','region');scroll.setAttribute('aria-label','図版の原寸表示');
      const img=figImage(f);if(img)scroll.append(img);
      native.append(scroll);
      const imgSmall=figImage(f);if(imgSmall)fig.append(imgSmall);
      fig.append(cap,links,native,figureText(f));return fig;
    }
    const toc=e('nav','reader-toc');toc.setAttribute('aria-label','記事の目次');
    toc.append(e('h2','','目次'));
    const ol=e('ol','');const sections=[];
    function targetButton(label,target){
      return button(label,()=>{
        const el=$(target);if(el){el.tabIndex=-1;el.focus({preventScroll:true});el.scrollIntoView({block:'start'});}
      },'toc-link');
    }
    for(let i=0;i<r.sections.length;i++){
      const s=r.sections[i],section=e('section','reader-section');
      const titleEl=e('h2','',s.heading);titleEl.id='reader-section-'+i;section.append(titleEl);
      ol.append(add(e('li'),targetButton(s.heading,titleEl.id)));
      for(const b of s.blocks){
        const blockEl=e('div','reader-block');
        blockEl.dataset.kind=b.kind;
        const text=e('p','reader-paragraph',b.text);const refs=citations(b.refs);
        if(refs)text.append(document.createTextNode(' '),refs);
        blockEl.append(e('div','reader-kind',kindLabels[b.kind]||b.kind),text);
        section.append(blockEl);
      }
      for(const x of r.figure_refs.filter(x=>mapped[id(x)]===i)){
        const f=articleFigure(x);if(f)section.append(f);
      }
      sections.push(section);
    }
    const fallback=r.figure_refs.filter(x=>mapped[id(x)]===undefined);
    if(fallback.length){
      const titleEl=e('h2','','図版');titleEl.id='reader-appendix';
      ol.append(add(e('li'),targetButton('図版',titleEl.id)));
      const appendix=add(e('section','reader-section'),titleEl);
      for(const x of fallback){const f=articleFigure(x);if(f)appendix.append(f);}
      sections.push(appendix);
    }
    // Number any remaining direct references without changing the evidence set.
    for(const k of direct.get(id(r))||[])if(!numbers.has(k))numbers.set(k,numbers.size+1);
    const evidenceHeading=e('h2','','参照と根拠資料');evidenceHeading.id='reader-evidence';
    ol.append(add(e('li'),targetButton('参照と根拠資料',evidenceHeading.id)));
    toc.append(ol);article.append(toc,...sections);
    const evidence=add(e('section','reader-section reader-evidence'),evidenceHeading);
    const numbered=e('ol','reader-refs');
    for(const [k,num] of numbers){
      const ref=by.get(k);if(!ref)continue;
      const li=e('li','');li.value=num;
      li.append(button(title(ref),()=>select(ref),'reference-title'),e('small','',k+' · '+status(ref)));numbered.append(li);
    }
    evidence.append(numbers.size?numbered:e('p','muted','直接参照なし'));
    const sourceIds=ancestry(id(r)).filter(k=>by.get(k)?.type==='source');
    if(sourceIds.length){
      const sl=e('ul','reader-sources');
      for(const k of sourceIds){
        const s=by.get(k);
        const li=add(e('li'),external(s.url,s.title),e('small','',s.publisher+' · '+(s.published_on||'日付未確認')+' · '+status(s)),
                     button('出典レコードを確認',()=>select(s),'subtle-action'));
        sl.append(li);
      }
      evidence.append(e('h3','','一次・二次情報源'),sl);
    }
    article.append(evidence);
    const audit=e('details','reader-disclosure reader-audit');
    audit.append(e('summary','','記録の版・生成情報'),e('p','',id(r)),e('p','','記録時刻：'+r.recorded_at),
      e('p','','生成モデル：'+r.model),e('p','','Manifest：'+r.manifest_id));
    const revisions=d.records.filter(x=>x.id===r.id&&x.revision!==r.revision);
    if(revisions.length)audit.append(e('h3','','他の版'),add(e('div','ref-list'),revisions.map(refLink)));
    const backlinks=reverse.get(id(r))||[];
    if(backlinks.length)audit.append(e('h3','','この版を参照する知識'),add(e('div','ref-list'),backlinks.map(refLink)));
    article.append(audit);
    return article;
  }
  function renderContent(){
    const root=$('content'),product=readerProduct();
    root.classList.toggle('reader-content',!!product);
    root.replaceChildren(...(product?[readerView(product)]:renderers[state.view]()));
    root.append(e('footer','footer','Physical AI Observatory · オフライン閲覧用 · Gitの版付き知識から生成'));
    $('breadcrumb').textContent=(viewLabels.get(state.view)||'概要')+(product?' / 精読':'');
  }
  function refLink(r){return add(button('',()=>select(r),'ref-link'),e('span','',title(r)),e('small','',`${id(r)} · ${status(r)}`));}
  function refsBlock(name,refs){const arr=[...new Set(refs)].map(k=>by.get(k)).filter(Boolean);return arr.length?block(name,add(e('div','ref-list'),arr.map(refLink))):null;}
  function block(name,...nodes){return add(e('section','detail-block'),e('h3','',name),nodes);}
  const paragraph=(s)=>e('p','',s||'未確認');
  function ancestry(k){const visited=new Set(),todo=[...(direct.get(k)||[])];while(todo.length){const x=todo.pop();if(visited.has(x))continue;visited.add(x);todo.push(...(direct.get(x)||[]));}return [...visited];}
  function external(url,label){try{const u=new URL(url);if(!['https:','http:'].includes(u.protocol))return null;const a=e('a','source-link',label||url);a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';return a;}catch{return null;}}
  function evidenceBlocks(r){return (r.evidence||[]).map(ev=>block('出典箇所',paragraph(ev.locator),paragraph(ev.support),by.has(id(ev.source))?refLink(by.get(id(ev.source))):null));}
  function figureBlock(r){const f=d.figures[id(r)];if(!f)return null;const fig=e('figure');fig.append(figImage(r),e('figcaption','',`${r.caption} / ${r.evidence_type}`));const links=e('div','tags');const a=e('a','action','SVG 保存');a.href=f.svg;a.download=id(r)+'.svg';links.append(a);if(f.png){const p=e('a','action','PNG 保存');p.href=f.png;p.download=id(r)+'.png';links.append(p);}return block('図解',fig,links,r.evaluation_conditions?paragraph(r.evaluation_conditions):null);}
  function renderDetail(){const root=$('detail');const product=readerProduct();const r=by.get(product?state.inspect:state.record);const workspace=root.parentElement;workspace.classList.toggle('reader-open',!!product);workspace.classList.toggle('reader-inspecting',!!product&&!!r);root.replaceChildren();root.hidden=!r;if(!r)return;const close=button('×',()=>product?closeInspector():go(state.view,'',state.center),'');close.setAttribute('aria-label','詳細を閉じる');root.append(add(e('div','detail-top'),e('span','eyebrow',typeLabels[r.type]),close));const b=e('div','detail-body');b.append(add(e('div','detail-title'),e('div','eyebrow',id(r)),e('h2','',title(r)),tags(status(r),r.entity_type?entityLabels[r.entity_type]:r.profile?profiles[r.profile]:null),e('small','',`記録時刻 ${r.recorded_at}`)));if(d.stale.includes(id(r)))b.append(e('p','warn','参照先に新しい版があります。内容を再評価してください。'));if(current.get(r.id)&&current.get(r.id).revision!==r.revision)b.append(e('p','warn','この記録は旧版です。参照時点を保持しています。'));switch(r.type){case 'entity':b.append(block('定義',paragraph(r.definition),r.name_ja?paragraph(r.name_ja):null,tags(...(r.aliases||[])),tags(...(r.categories||[])),button('関係図で探索',()=>openAtlas(r))),block('識別情報',...(r.identity_uris||[]).map(u=>external(u,u)),paragraph(`初回観測: ${r.first_observed_on} / 最終確認: ${r.last_reviewed_on||'未確認'}`)));break;case 'product':b.append(block('対象期間',paragraph(`${r.period.start} 〜 ${r.period.end}`),paragraph(`生成モデル: ${r.model} / ${r.manifest_id}`)));for(const s of r.sections){const body=block(s.heading);for(const item of s.blocks){body.append(e('div',`kind ${item.kind}`,{fact:'事実',analysis:'考察',hypothesis:'仮説',action:'行動案',context:'背景'}[item.kind]||item.kind),paragraph(item.text));if(item.refs.length)body.append(add(e('div','ref-list'),item.refs.map(x=>by.get(id(x))).filter(Boolean).map(refLink)));}b.append(body);}for(const f of r.figure_refs){const fr=by.get(id(f));if(fr)b.append(figureBlock(fr));}break;case 'event':b.append(block('出来事',paragraph(r.summary),paragraph(`発生日: ${r.occurred_on||'未確認'} / 発表日: ${r.published_on||'未確認'} / 観測日: ${r.observed_on}`),tags(r.event_kind)));break;case 'claim':b.append(block('主張',paragraph(r.statement)),block('評価・確認条件',paragraph(r.conditions),tags(r.claim_kind)));break;case 'source':b.append(block('情報源',external(r.url,r.url),paragraph(`${r.publisher} / ${r.source_kind} / 発表日 ${r.published_on||'未確認'} / 取得日 ${r.retrieved_on}`),r.notes?paragraph(r.notes):null));break;case 'relation':b.append(block('関係',paragraph(`${relLabels[r.relation_type]||r.relation_type} (${r.relation_type})`),refLink(by.get(id(r.subject))),e('small','','→'),refLink(by.get(id(r.object))),paragraph(`有効期間: ${r.effective_from||'未確認'} 〜 ${r.effective_until||'未確認'}`)));break;case 'hypothesis':b.append(block('仮説',paragraph(r.statement)),block('検証方法',paragraph(r.test_plan)),block('反証条件',paragraph(r.refutation_condition)));{const a=refsBlock('支持する根拠',r.support_refs.map(id)),c=refsBlock('反証する根拠',r.counterevidence_refs.map(id));if(a)b.append(a);if(c)b.append(c);}break;case 'insight':b.append(block('解釈',paragraph(r.interpretation)),block('限界',paragraph(r.limitations)));break;case 'figure':b.append(figureBlock(r));break;case 'candidate':b.append(block('未確定語彙',paragraph(r.raw_term),paragraph(r.context),paragraph(r.proposed_type)));break;default:break;}
    b.append(...evidenceBlocks(r));const directBlock=refsBlock('直接参照',direct.get(id(r))||[]);if(directBlock)b.append(directBlock);const sources=ancestry(id(r)).filter(k=>by.get(k)?.type==='source');const src=refsBlock('根拠資料（参照を遡る）',sources);if(src)b.append(src);const backlinks=refsBlock('この版を参照する知識',(reverse.get(id(r))||[]).map(id));if(backlinks)b.append(backlinks);if(r.type==='entity'){const es=(reverse.get(id(r))||[]).filter(x=>x.type==='event');const claims=new Set(es.flatMap(x=>x.claim_refs.map(id)));const linked=products.filter(p=>(direct.get(id(p))||[]).some(k=>claims.has(k)));const lr=refsBlock('関連レポート（同じ主張を参照）',linked.map(id));if(lr)b.append(lr);}const revisions=refsBlock('他の版',d.records.filter(x=>x.id===r.id&&x.revision!==r.revision).map(id));if(revisions)b.append(revisions);root.append(b);root.scrollTop=0;
  }
  function render(){nav();renderContent();renderDetail();}
  $('snapshot').textContent=d.as_of?'記録基準日 '+d.as_of+' · '+d.record_count+'件':'閲覧可能な知識なし';
  $('nav-toggle').addEventListener('click',()=>setMenu($('nav').dataset.open!=='true'));
  function clearSearch(){
    query='';$('search').value='';
    if(state.view==='search')go(searchOrigin);
    $('search').focus();
  }
  $('search').addEventListener('input',()=>{
    query=$('search').value;
    filter={a:'',b:''};page=1;
    if(!query.trim()&&state.view==='search'){go(searchOrigin);return;}
    if(state.view==='search'&&readerProduct()){go('search');return;}
    if(state.view!=='search'){
      if(!query.trim())return;
      searchOrigin=state.view;setMenu(false);go('search');
    }else renderContent();
  });
  $('clear-search').addEventListener('click',clearSearch);
  window.addEventListener('hashchange',sync);
  window.addEventListener('keydown',ev=>{
    if(ev.key!=='Escape')return;
    if(readerProduct()){if(state.inspect)closeInspector();else closeReader();return;}
    if(state.record){go(state.view,'',state.center);return;}
    if($('nav').dataset.open==='true'){setMenu(false);$('nav-toggle').focus();return;}
    if(document.activeElement===$('search')&&query)clearSearch();
  });
  render();
})();
