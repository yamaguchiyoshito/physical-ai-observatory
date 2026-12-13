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
  const textIndex=new Map(rows.map(r=>[id(r),norm([r.title,r.canonical_name,r.name_ja,...(r.aliases||[]),r.definition,r.statement,r.summary,r.interpretation,r.raw_term,r.publisher,r.url,r.message,r.caption,r.conditions,r.evaluation_conditions,r.profile,r.entity_type,r.event_kind,...(r.categories||[]),...(r.sections||[]).flatMap(s=>[s.heading,...s.blocks.map(b=>b.text)])].filter(Boolean).join('\n'))]));
  const e=(tag,cls,txt)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(txt!==undefined&&txt!==null)x.textContent=String(txt);return x;};
  const add=(p,...children)=>{children.flat().filter(Boolean).forEach(c=>p.append(c));return p;};
  const button=(text,fn,cls='action')=>{const b=e('button',cls,text);b.type='button';b.addEventListener('click',fn);return b;};
  const tag=s=>e('span','tag',s);
  const tags=(...ss)=>add(e('div','tags'),ss.filter(Boolean).map(tag));
  const status=r=>statusLabels[r.status]||r.status;
  const describe=r=>r.definition||r.summary||r.statement||r.interpretation||r.message||r.raw_term||r.publisher||r.sections?.[0]?.blocks?.[0]?.text||'';
  const short=(s,n=124)=>String(s||'').length>n?String(s).slice(0,n)+'…':String(s||'');
  const heading=(name,desc)=>add(e('div','heading'),e('h1','',name),desc?e('p','',desc):null);
  const panel=(name,...parts)=>add(e('section','panel'),e('h2','',name),parts);
  const empty=(msg='該当する記録がありません。')=>e('div','empty',msg);
  const svg=(tag,attrs={})=>{const x=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))x.setAttribute(k,String(v));return x;};
  // Local visual grammar: trusted, fixed path data, no external SVG or dynamic markup.
  const glyphs=Object.freeze({
    overview:'M3 3H10V10H3ZM14 3H21V10H14ZM3 14H10V21H3ZM14 14H21V21H14Z',
    calendar:'M4 5H20V21H4ZM4 10H20M8 3V7M16 3V7M8 14H10M14 14H16M8 17H10',
    book:'M12 5C9 3 6 3 3 4V19C6 18 9 18 12 20C15 18 18 18 21 19V4C18 3 15 3 12 5ZM12 5V20',
    dictionary:'M5 3H19V21H5ZM8 3V21M11 15L14 8L17 15M12 13H16',
    people:'M9 11A4 4 0 1 0 9 3A4 4 0 1 0 9 11ZM2 21V19C2 15 5 13 9 13S16 15 16 19V21M17 5A4 4 0 0 1 17 11M18 14C21 15 22 17 22 21',
    network:'M12 3L21 10L17 21H7L3 10ZM12 3V12M3 10L12 12L21 10M12 12L7 21M12 12L17 21',
    chart:'M3 3V21H21M7 17V12M12 17V8M17 17V4',
    image:'M3 4H21V20H3ZM7 8H7.1M3 17L9 11L13 15L17 10L21 14',
    briefcase:'M3 7H21V20H3ZM8 7V4H16V7M3 13H21M10 12V15H14V12',
    link:'M9 15L15 9M7 13L5 15A4 4 0 0 0 11 21L15 17A4 4 0 0 0 15 11M17 11L19 9A4 4 0 0 0 13 3L9 7A4 4 0 0 0 9 13',
    search:'M10 17A7 7 0 1 0 10 3A7 7 0 1 0 10 17ZM15 15L21 21',
    filter:'M4 6H20M7 12H17M10 18H14M8 4V8M15 10V14M12 16V20',
    back:'M20 12H4M4 12L10 6M4 12L10 18',
    forward:'M4 12H20M20 12L14 6M20 12L14 18',
    menu:'M4 6H20M4 12H20M4 18H20',
    list:'M9 6H21M9 12H21M9 18H21M3 6H4M3 12H4M3 18H4',
    expand:'M9 4H4V9M15 4H20V9M4 15V20H9M20 15V20H15',
    download:'M12 3V16M7 11L12 16L17 11M4 17V21H20V17',
    external:'M14 4H20V10M20 4L10 14M11 5H4V20H19V13',
    close:'M6 6L18 18M18 6L6 18',
    check:'M12 21A9 9 0 1 0 12 3A9 9 0 1 0 12 21ZM8 12L11 15L16 9',
    pending:'M12 3A9 9 0 0 1 18 5M20 8A9 9 0 0 1 21 12M20 16A9 9 0 0 1 16 20M12 21A9 9 0 0 1 8 20M5 17A9 9 0 0 1 3 12M4 8A9 9 0 0 1 8 4',
    caution:'M12 3L22 20H2ZM12 9V14M12 17H12.1',
    circle:'M12 21A9 9 0 1 0 12 3A9 9 0 1 0 12 21Z',
    building:'M4 21V4H16V21M16 10H20V21M2 21H22M8 8H12M8 12H12M8 16H12',
    person:'M12 12A4 4 0 1 0 12 4A4 4 0 1 0 12 12ZM4 21V19C4 16 7 14 12 14S20 16 20 19V21',
    announce:'M3 10V15H7L18 20V4L7 10ZM7 15L9 21M21 9V15',
    release:'M4 8L12 3L20 8V17L12 22L4 17ZM4 8L12 13L20 8M12 13V22',
    research:'M9 3H15M10 3V10L4 19Q3 21 6 21H18Q21 21 20 19L14 10V3M7 15H17',
    funding:'M12 3V21M17 7H10Q6 7 6 10T10 13H14Q18 13 18 16T14 19H7',
    partnership:'M3 12L7 8L11 12L15 8L21 14M3 12L7 20L10 17L13 20L17 16L20 13',
    acquisition:'M3 5H10V12H3ZM14 12H21V19H14ZM10 8H17V12M17 9L20 12L17 15',
    deploy:'M4 20H20M7 20V14H17V20M12 3V13M8 9L12 13L16 9',
    policy:'M5 3H19V21H5ZM8 8H16M8 12H16M8 16H13',
    correction:'M5 5H19V19H5ZM8 12L11 15L16 9',
    fact:'M5 3H16L20 7V21H5ZM16 3V7H20M8 13L11 16L16 11',
    analysis:'M12 3A7 7 0 0 0 7 15L9 17H15L17 15A7 7 0 0 0 12 3ZM9 20H15M12 8V13',
    hypothesis:'M12 3A9 9 0 0 1 21 12A9 9 0 0 1 12 21A9 9 0 0 1 3 12A9 9 0 0 1 12 3ZM9 9Q9 6 12 6T15 9Q15 11 12 12V14M12 17H12.1',
    action:'M4 12H20M20 12L14 6M20 12L14 18',
    context:'M12 21A9 9 0 1 0 12 3A9 9 0 1 0 12 21ZM12 11V17M12 7H12.1'
  });
  const navGlyph={today:'overview',timeline:'calendar',reports:'book',lexicon:'dictionary',players:'people',atlas:'network',radar:'chart',figures:'image',business:'briefcase',evidence:'link'};
  const eventGlyph={announcement:'announce',release:'release',research:'research',funding:'funding',partnership:'partnership',acquisition:'acquisition',deployment:'deploy',policy:'policy',correction:'correction',other:'circle'};
  const statusGlyph={draft:'pending',approved:'check',verified:'check',established:'check',candidate:'pending',proposed:'pending',testing:'pending',supported:'check',refuted:'caution',dormant:'circle',reviewed:'check',disputed:'caution',retracted:'caution',corrected:'caution',deprecated:'caution',merged:'circle',rejected:'caution',retired:'circle',withdrawn:'caution',resolved:'check'};
  function glyph(name){
    const node=svg('svg',{viewBox:'0 0 24 24',class:'ui-glyph','aria-hidden':'true',focusable:'false',fill:'none',stroke:'currentColor','stroke-width':1.75,'stroke-linecap':'round','stroke-linejoin':'round'});
    node.dataset.glyph=name;
    node.append(svg('path',{d:glyphs[name]||glyphs.circle}));
    return node;
  }
  function labeled(node,name,label,{only=false}={}){
    node.replaceChildren(glyph(name));
    node.classList.add('glyph-label');
    if(only){node.setAttribute('aria-label',label);node.title=label;node.classList.add('glyph-only');}
    else node.append(e('span','glyph-text',label));
    return node;
  }
  const categoryTag=label=>e('span','category-tag',label);
  const profileLabel=key=>e('span','profile-label',profiles[key]||key);
  const dateLabel=value=>e('span','date-label',value);
  const periodLabel=r=>dateLabel(r.period.start+' 〜 '+r.period.end);
  function statusMark(r){
    const name=statusGlyph[r.status]||'circle';
    const node=labeled(e('span','status-mark'),name,status(r));
    node.dataset.tone=name==='caution'?'warning':'neutral';
    return node;
  }
  function categoryTags(values,limited=false){
    const max=d.presentation.ui_components.category_tag_limit;
    const unique=[...new Set(values||[])].filter(Boolean);
    return unique.length?add(e('div','category-tags'),(limited?unique.slice(0,max):unique).map(categoryTag)):null;
  }
  function entityTypeMark(r){
    const type=entityLabels[r.entity_type]||r.entity_type;
    return r.entity_type==='organization'||r.entity_type==='person'
      ?labeled(e('span','entity-type-mark'),r.entity_type==='organization'?'building':'person',type):categoryTag(type);
  }
  const eventMark=r=>labeled(e('span','event-mark'),eventGlyph[r.event_kind]||'circle',eventKinds[r.event_kind]||r.event_kind);
  function appliedChips(container,selects){
    container.replaceChildren();
    for(const s of selects){
      if(!s.value||!Array.from(s.options).some(o=>o.value===''))continue;
      const label=s.getAttribute('aria-label');
      const value=s.selectedOptions[0]?.textContent||s.value;
      const chip=button('',()=>{
        s.value='';s.dispatchEvent(new Event('change',{bubbles:true}));
        const controls=$('content').querySelectorAll('select');
        Array.from(controls).find(el=>el.getAttribute('aria-label')===label)?.focus();
      },'filter-chip');
      chip.setAttribute('aria-label',label+'：'+value+'を解除');
      chip.append(e('span','',value),glyph('close'));
      container.append(chip);
    }
    container.hidden=!container.childElementCount;
  }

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
  let listDensity='standard', readerReturn=null, inspectorTrigger=null, readerNavigation=false;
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
  function openAtlas(r){filter={a:'',b:''};go('atlas','',atlasKey(r));}
  function goFiltered(view,a='',b=''){if(view==='lexicon'){exploreState.lexicon.query='';exploreState.lexicon.letter='';}if(view==='timeline')exploreState.timeline.query='';go(view,'','',{a,b});}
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
    if(!isReader||previous.record!==state.record)readerNavigation=false;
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
    if(!isReader&&!state.record&&state.view!=='search'&&(previous.view!==state.view||(state.view==='atlas'&&previous.center!==state.center))){window.scrollTo(0,0);focusContent();}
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
          labeled(b,navGlyph[v.id],v.label);b.dataset.view=v.id;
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
  function filters(a,b,count){const f=e('div','filterbar');if(a)f.append(dropdown(a[0],a[1],filter.a,v=>setFilter('a',v)));if(b)f.append(dropdown(b[0],b[1],filter.b,v=>setFilter('b',v)));const label=e('span','count',`${count.toLocaleString('ja-JP')} 件`);label.setAttribute('role','status');f.append(label);const chips=e('div','filter-chips');appliedChips(chips,f.querySelectorAll('select'));f.append(chips);return f;}
  function row(r,brief){const v=e('div','list-row');const box=e('div');box.append(button(title(r),()=>select(r),'row-title'));const text=brief===undefined?describe(r):brief;if(text)box.append(e('p','',short(text,150)));box.append(add(e('div','record-meta'),r.type==='event'?eventMark(r):r.entity_type?entityTypeMark(r):r.profile?profileLabel(r.profile):categoryTag(typeLabels[r.type]||r.type),statusMark(r),date(r)?dateLabel(date(r)):null));return add(v,box);}
  function figImage(r){const f=d.figures[id(r)];if(!f)return null;const img=e('img');img.src=f.svg;img.alt=r.message||r.title;img.loading='lazy';if(f.width&&f.height){img.width=Math.ceil(f.width);img.height=Math.ceil(f.height);}return img;}
  // A single figure surface. Default to original size; fitting the whole
  // drawing is an explicit overview operation, not a claim of legibility.
  const figureFrames=new Set();
  function updateFigureFrame(frame){
    const display=frame.closest('.figure-display'),img=frame.querySelector('img'),toggle=display?.querySelector('.figure-scale-toggle'),hint=display?.querySelector('.figure-scroll-hint');
    if(!display||!img||!toggle||!hint||!frame.clientWidth)return;
    const width=img.naturalWidth||img.width;
    const wide=width>frame.clientWidth+1;
    if(!wide)display.dataset.mode='native';
    const fit=display.dataset.mode==='fit';
    toggle.hidden=!wide;hint.hidden=!wide||fit;
    const modeLabel=fit?'原寸表示':'全体表示';
    if(toggle.textContent!==modeLabel)labeled(toggle,fit?'expand':'image',modeLabel);
    frame.tabIndex=wide&&!fit?0:-1;
    frame.setAttribute('aria-label',fit?'図版の全体表示':wide?'図版の原寸表示（横スクロール可能）':'図版の原寸表示');
  }
  const figureResize=new ResizeObserver(entries=>{for(const entry of entries)if(entry.target.isConnected)updateFigureFrame(entry.target);});
  function pruneFigureFrames(){for(const frame of figureFrames)if(!frame.isConnected){figureResize.unobserve(frame);figureFrames.delete(frame);}}
  function figureDisplay(r){
    const img=figImage(r);if(!img)return null;
    const display=e('div','figure-display');display.dataset.mode='native';
    const frame=add(e('div','figure-native'),img);frame.setAttribute('role','region');
    frame.setAttribute('aria-label','図版の原寸表示');frame.tabIndex=-1;
    const hint=e('span','muted figure-scroll-hint','横にスクロール');hint.hidden=true;
    let nativeScroll=0;
    const toggle=button('',()=>{
      const fit=display.dataset.mode==='fit';
      if(!fit)nativeScroll=frame.scrollLeft;
      display.dataset.mode=fit?'native':'fit';
      updateFigureFrame(frame);frame.scrollLeft=fit?nativeScroll:0;
    },'subtle-action figure-scale-toggle');
    labeled(toggle,'image','全体表示');toggle.hidden=true;
    const tools=add(e('div','figure-view-tools'),hint,toggle);
    display.append(tools,frame);
    img.addEventListener('load',()=>updateFigureFrame(frame));
    requestAnimationFrame(()=>{if(frame.isConnected){figureFrames.add(frame);figureResize.observe(frame);updateFigureFrame(frame);}});
    return display;
  }
  function card(r){const p=e('article','card');if(r.type==='figure'){const img=figImage(r);if(img)p.append(add(e('figure'),img));}p.append(add(e('div','record-meta'),r.profile?profileLabel(r.profile):categoryTag(typeLabels[r.type])),button(title(r),()=>select(r),''));if(describe(r))p.append(e('p','',short(describe(r),120)));p.append(add(e('div','record-meta'),statusMark(r),date(r)?dateLabel(date(r)):null));return p;}
  function paged(list,kind='rows',group=null){const wrap=e('div','panel');if(!list.length)return empty();const size=kind==='cards'?18:30;const max=Math.ceil(list.length/size);page=Math.min(page,max);const part=list.slice((page-1)*size,page*size);const body=e('div',kind);let prev=null;for(const r of part){if(group){const g=group(r);if(g!==prev){body.append(e('div','timeline-group',g));prev=g;}}body.append(kind==='cards'?card(r):row(r));}wrap.append(body);if(max>1){const prev=button('前へ',()=>{page--;renderContent();});prev.disabled=page===1;const next=button('次へ',()=>{page++;renderContent();});next.disabled=page===max;wrap.append(add(e('div','pager'),prev,e('span','muted',`${page} / ${max} ページ`),next));}return wrap;}
  const events=rows.filter(r=>r.type==='event').sort(sortRecent),products=rows.filter(r=>r.type==='product').sort(sortRecent),entities=rows.filter(r=>r.type==='entity'),relations=rows.filter(r=>r.type==='relation');
  const months=[...new Set([...events,...products].map(r=>date(r).slice(0,7)).filter(Boolean))].sort().reverse();
  const monthOpts=months.map(pair);
  function monthChart(){const chart=e('div','month-chart');const counts=new Map();for(const r of events){const m=date(r).slice(0,7);if(m)counts.set(m,(counts.get(m)||0)+1);}const known=[...counts.keys()].sort();if(!known.length)return empty('期間内の出来事はありません。');const end=known.at(-1),year=Number(end.slice(0,4)),month=Number(end.slice(5,7));const vals=[];for(let i=11;i>=0;i--){const dt=new Date(Date.UTC(year,month-1-i,1));const k=dt.toISOString().slice(0,7);vals.push([k,counts.get(k)||0]);}const max=Math.max(1,...vals.map(x=>x[1]));for(const [m,v] of vals){const b=button('',()=>{exploreState.timeline.basis='event';goFiltered('timeline',m);},'');b.setAttribute('aria-label',`${m} ${v}件の出来事`);const g=svg('svg',{viewBox:'0 0 30 104',preserveAspectRatio:'none','aria-hidden':'true'});g.append(svg('rect',{x:3,y:0,width:24,height:104,rx:2,fill:'var(--color-pale-slate)'}),svg('rect',{x:3,y:104-104*v/max,width:24,height:104*v/max,rx:2,fill:'var(--ui-primary)'}));b.append(g,e('strong','',v),e('small','',`${Number(m.slice(5))}月`));chart.append(b);}return chart;}
  function today(){
    const latestEvent=events[0];
    const latestReport=products.find(r=>r.profile==='daily-standard')||products[0];
    const editions=['brief','academy','research','executive','business'];
    const purpose={brief:'1分で把握',academy:'仕組みを理解',research:'研究を検証',executive:'資源配分を判断',business:'事業を探索'};
    const reading=e('div','edition-grid');
    for(const profile of editions){
      const product=products.find(r=>r.profile===profile);
      const item=e('section','edition-item');
      item.append(add(e('header','edition-heading'),profileLabel(profile),e('h3','',purpose[profile])));
      if(product){
        item.append(button(title(product),()=>go('reports',id(product)),'edition-title'),
                    add(e('div','record-meta'),dateLabel(product.period.end),statusMark(product)),
                    button('一覧を見る',()=>goFiltered('reports',profile),'subtle-action'));
      }else{
        item.append(e('p','muted','未収録'));
      }
      reading.append(item);
    }
    const feature=latestEvent
      ?add(e('section','feature'),e('div','eyebrow','直近の出来事 · 発生・発表日順'),
           add(e('div','feature-meta record-meta'),eventMark(latestEvent),dateLabel(date(latestEvent)||'日付未確認'),statusMark(latestEvent)),
           button(title(latestEvent),()=>go('timeline',id(latestEvent)),'feature-title'),
           e('p','feature-summary',short(latestEvent.summary,260)),
           button('タイムラインを見る',()=>go('timeline'),'subtle-action'))
      :empty('閲覧可能な出来事はありません。');
    const lead=latestReport?add(e('section','reading-lead'),
      e('div','reading-lead-label','最新の標準レポート'),
      e('h2','',title(latestReport)),
      add(e('div','reading-lead-meta record-meta'),profileLabel(latestReport.profile),periodLabel(latestReport),statusMark(latestReport)),
      e('p','reading-lead-summary',short(describe(latestReport),220)),
      add(e('div','reading-lead-actions'),readerLink(latestReport,'精読する'),button('レポート一覧',()=>go('reports'),'action'))):null;
    if(lead&&latestReport.profile!=='daily-standard')lead.querySelector('.reading-lead-label').textContent='最新の収録レポート';
    return [heading('概要'),lead||empty('閲覧可能なレポートはありません。'),
            panel('目的に合わせて読む',reading),feature,
            events.length>1?panel('最近の出来事',add(e('div','rows'),events.slice(1,5).map(r=>row(r)))):null];
  }
  function readerLink(r,label='精読する',view='reports'){
    const a=labeled(e('a','read-link'),'book',label);a.href=route(view,id(r));
    a.setAttribute('aria-label',label+'：'+title(r));
    a.addEventListener('click',ev=>{if(ev.button===0&&!ev.ctrlKey&&!ev.metaKey&&!ev.shiftKey&&!ev.altKey){ev.preventDefault();go(view,id(r));}});
    return a;
  }
  function reportListItem(r){
    const item=e('article','report-item');
    const header=add(e('div','report-meta'),profileLabel(r.profile),periodLabel(r));
    const open=button(title(r),()=>select(r),'report-title');
    open.dataset.record=id(r);
    item.append(header,open);
    if(listDensity!=='compact')item.append(e('p','report-excerpt',short(describe(r),180)));
    item.append(add(e('div','report-actions'),statusMark(r),readerLink(r)));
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
    const body=[heading('レポート'),tools,list.length?result:empty()];
    if(max>1){
      const prev=button('前へ',()=>{page--;renderContent();focusContent();});prev.disabled=page===1;
      const next=button('次へ',()=>{page++;renderContent();focusContent();});next.disabled=page===max;
      body.push(add(e('div','pager'),prev,e('span','muted',page+' / '+max+' ページ'),next));
    }
    return body;
  }
  // Exploration views: all indices use visible exact record revisions. They
  // describe recorded relationships, not inferred importance or capability.
  const exploreState={timeline:{query:'',basis:'event',order:'desc'},lexicon:{query:'',letter:''},players:{query:''},figures:{query:''},atlas:{query:'',trail:[],limits:{}}};
  const eventKinds={announcement:'発表',release:'提供開始',research:'研究',funding:'資金調達',partnership:'提携',acquisition:'買収',deployment:'導入',policy:'政策',correction:'訂正',other:'その他'};
  const figureTypeLabels={architecture:'構造',causal:'因果',comparison:'比較',timeline:'時系列',landscape:'ランドスケープ',quantitative:'定量比較'};
  const eventByEntity=new Map(), relationsByEntity=new Map();
  function indexAdd(map,k,r){if(!map.has(k))map.set(k,[]);map.get(k).push(r);}
  for(const r of events)for(const x of r.entity_refs)indexAdd(eventByEntity,id(x),r);
  for(const r of relations)for(const k of new Set([id(r.subject),id(r.object)]))indexAdd(relationsByEntity,k,r);
  const atlasKey=r=>current.get(r.id)&&id(current.get(r.id))===id(r)?r.id:id(r);
  function atlasRecord(k){const r=by.get(k)||current.get(k);return r?.type==='entity'?r:null;}
  function explorerButton(label,fn,cls='explore-link') {return button(label,fn,cls);}
  function matchTerms(r,q){const tokens=norm(q).trim().split(/\s+/).filter(Boolean);const hay=textIndex.get(id(r))||norm([title(r),r.name_ja,...(r.aliases||[]),r.definition].filter(Boolean).join(' '));return tokens.every(t=>hay.includes(t));}
  function localSearch(label,value,fn){const l=e('label','explore-search');l.append(e('span','',label));const input=e('input');input.type='search';input.value=value;input.placeholder='名前・別名・用語で絞り込む';input.setAttribute('aria-label',label);input.addEventListener('input',()=>fn(input.value));l.append(input);return l;}
  function choice(label,opts,value,fn){const l=e('label','explore-choice');l.append(e('span','',label));const s=e('select');s.setAttribute('aria-label',label);for(const [k,v] of opts){const o=e('option','',v);o.value=k;s.append(o);}s.value=value;s.addEventListener('change',()=>fn(s.value));l.append(s);return l;}
  function collection(options){
    const tools=e('div','explore-tools'),results=e('div','explore-results'),count=e('p','explore-count'),chips=e('div','filter-chips');count.setAttribute('role','status');
    const settings=options.settings;
    function draw(){
      const all=options.list();const size=options.size||24,max=Math.max(1,Math.ceil(all.length/size));page=Math.max(1,Math.min(page,max));
      count.textContent=all.length.toLocaleString('ja-JP')+'件'+(all.length?' · '+((page-1)*size+1)+'–'+Math.min(page*size,all.length)+'件を表示':'');
      const data=all.slice((page-1)*size,page*size);
      appliedChips(chips,tools.querySelectorAll('select'));
      results.replaceChildren(data.length?options.render(data):empty('条件に一致する記録はありません。'));
      if(max>1){const prev=button('前へ',()=>{page--;draw();count.tabIndex=-1;count.focus();});prev.disabled=page===1;const next=button('次へ',()=>{page++;draw();count.tabIndex=-1;count.focus();});next.disabled=page===max;results.append(add(e('div','pager'),prev,e('span','muted',page+' / '+max+' ページ'),next));}
    }
    function change(){page=1;draw();}
    function refresh(label){page=1;renderContent();const controls=$('content').querySelectorAll('select,input');for(const el of controls){if(el.getAttribute('aria-label')===label){el.focus();break;}}}
    tools.append(localSearch(options.searchLabel,settings.query,q=>{settings.query=q;change();}));
    tools.append(...options.controls(change,refresh));
    const clear=explorerButton('条件をクリア',()=>{settings.query='';filter={a:'',b:''};if(options.reset)options.reset();page=1;renderContent();$('content').querySelector('.explore-search input')?.focus();},'subtle-action');
    tools.append(clear);draw();return [tools,chips,count,results];
  }
  function timelineDate(r,basis){return basis==='published'?r.published_on||'':basis==='observed'?r.observed_on||'':r.occurred_on||r.published_on||'';}
  function timelineBasisLabel(r,basis){return basis==='published'?'発表日':basis==='observed'?'観測日':r.occurred_on?'発生日':r.published_on?'発表日（代替）':'日付未確認';}
  function timeline(){
    const st=exploreState.timeline,basis=st.basis;
    const dates=events.map(r=>timelineDate(r,basis));
    const ms=[...new Set(dates.filter(Boolean).map(v=>v.slice(0,7)))].sort().reverse().map(pair);
    if(dates.includes(''))ms.push(['unknown','日付未確認']);
    // Keep the selected month visible when linking from the overview chart.
    if(filter.a&&!ms.some(x=>x[0]===filter.a))ms.push([filter.a,filter.a]);
    const kinds=[...new Set(events.map(r=>r.event_kind))].sort().map(k=>[k,eventKinds[k]||k]);
    const out=collection({settings:st,searchLabel:'出来事を検索',size:24,
      controls:(draw,refresh)=>[
        choice('時間軸',[['event','発生日（不明時は発表日）'],['published','発表日'],['observed','観測日']],st.basis,v=>{st.basis=v;filter.a='';refresh('時間軸');}),
        choice('対象月',[['','すべて'],...ms],filter.a,v=>{filter.a=v;draw();}),
        choice('出来事の種類',[['','すべて'],...kinds],filter.b,v=>{filter.b=v;draw();}),
        choice('並び順',[['desc','新しい順'],['asc','古い順']],st.order,v=>{st.order=v;draw();})],
      list:()=>events.filter(r=>matchTerms(r,st.query)&&(!filter.a||(timelineDate(r,basis).slice(0,7)||'unknown')===filter.a)&&(!filter.b||r.event_kind===filter.b)).sort((a,b)=>{
        const x=timelineDate(a,basis),y=timelineDate(b,basis);if(!x||!y)return Number(!x)-Number(!y)||title(a).localeCompare(title(b),'ja');return (st.order==='asc'?x.localeCompare(y):y.localeCompare(x))||title(a).localeCompare(title(b),'ja');}),
      reset:()=>{st.basis='event';st.order='desc';},render:data=>{
        const root=e('div','timeline-stream');let month=null;
        for(const r of data){const day=timelineDate(r,basis),m=day.slice(0,7)||'日付未確認';if(m!==month){root.append(e('h2','timeline-month',m));month=m;}
          const dateBox=add(e('div','timeline-date'),e('strong','',day||'不明'),e('small','',timelineBasisLabel(r,basis)));
          const body=e('div','timeline-entry-body');body.append(add(e('div','explore-meta'),eventMark(r),statusMark(r)),explorerButton(title(r),()=>select(r),'explore-title'),e('p','',r.summary));
          const primaryDate=basis==='observed'?'observed_on':basis==='published'?'published_on':r.occurred_on?'occurred_on':r.published_on?'published_on':'';
          const ds=e('div','explore-meta event-dates');for(const [key,label] of [['occurred_on','発生'],['published_on','発表'],['observed_on','観測']])if(key!==primaryDate)ds.append(e('span','',label+' '+(r[key]||'未確認')));body.append(ds);
          const links=e('div','explore-related');for(const x of r.entity_refs.slice(0,4)){const a=by.get(id(x));if(a)links.append(explorerButton(title(a),()=>select(a)));}if(r.entity_refs.length>4)links.append(explorerButton('他 '+(r.entity_refs.length-4)+' 件',()=>select(r)));if(links.childElementCount)body.append(links);
          root.append(add(e('article','timeline-entry'),dateBox,body));
        }return root;}});
    return [heading('タイムライン','時間軸を切り替え、技術の発展と実際の観測時点を分けて読む。'),e('p','notice-text','遡及登録された出来事は、観測日に集中することがあります。発生日と発表日、観測日を混同しません。'),...out];
  }
  function alphabet(r){const a=norm(title(r)).charAt(0).toUpperCase();return /^[A-Z]$/.test(a)?a:/^[0-9]$/.test(a)?'0–9':'その他';}
  function entityMeta(r){return add(e('div','explore-meta'),entityTypeMark(r),statusMark(r));}
  function entityLinks(r,{showRecent=true}={}){const links=e('div','explore-related');if(validViews.has('atlas'))links.append(explorerButton('関係を探索',()=>openAtlas(r)));const recent=(eventByEntity.get(id(r))||[])[0];if(showRecent&&recent)links.append(explorerButton('最近の出来事',()=>go('timeline',id(recent))));return links.childElementCount?links:null;}
  function dictionaryEntry(r){const item=e('article','dictionary-entry');const name=explorerButton(title(r),()=>select(r),'explore-title');name.dataset.record=id(r);item.append(name,entityMeta(r));if(r.name_ja&&r.name_ja!==title(r))item.append(e('p','dictionary-name-ja',r.name_ja));if(r.aliases.length)item.append(e('p','explore-meta','別名：'+r.aliases.join(' / ')));item.append(e('p','dictionary-definition',r.definition));add(item,categoryTags(r.categories,true));add(item,entityLinks(r));return item;}
  function playerEntry(r){const item=e('article','player-entry');const name=explorerButton(title(r),()=>select(r),'explore-title');name.dataset.record=id(r);item.append(name,entityMeta(r));if(r.name_ja&&r.name_ja!==title(r))item.append(e('p','dictionary-name-ja',r.name_ja));item.append(e('p','',r.definition));if(r.aliases.length)item.append(e('p','explore-meta','別名：'+r.aliases.join(' / ')));const recent=(eventByEntity.get(id(r))||[])[0];if(recent)item.append(add(e('div','player-recent'),e('small','','最近の関連観測 · '+(date(recent)||'日付未確認')),explorerButton(title(recent),()=>go('timeline',id(recent)))));add(item,entityLinks(r,{showRecent:false}));return item;}
  function lexicon(players=false){
    const st=players?exploreState.players:exploreState.lexicon;
    const all=entities.filter(r=>!players||['organization','person'].includes(r.entity_type));
    const cats=[...new Set(all.flatMap(r=>r.categories||[]))].sort().map(pair);
    const types=Object.entries(entityLabels).filter(([k])=>!players||['organization','person'].includes(k));
    const letters=[...new Set(all.map(alphabet))].sort();
    const out=collection({settings:st,searchLabel:players?'企業・人物を検索':'用語・別名を検索',size:players?18:24,
      controls:(draw)=>[choice('語彙の種類',[['','すべて'],...types],filter.a,v=>{filter.a=v;draw();}),choice('技術カテゴリ',[['','すべて'],...cats],filter.b,v=>{filter.b=v;draw();}),...(!players?[choice('名称索引',[['','すべて'],...letters.map(pair)],st.letter,v=>{st.letter=v;draw();})]:[])],
      list:()=>all.filter(r=>matchTerms(r,st.query)&&(!filter.a||r.entity_type===filter.a)&&(!filter.b||r.categories.includes(filter.b))&&(players||!st.letter||alphabet(r)===st.letter)).sort((a,b)=>title(a).localeCompare(title(b),'ja')),
      reset:()=>{if(!players)st.letter='';},render:data=>{const root=e('div',players?'player-directory':'dictionary-list');for(const r of data)root.append(players?playerEntry(r):dictionaryEntry(r));return root;}});
    return [heading(players?'プレイヤー':'用語集'),players?null:e('p','notice-text','定義と関連は記録の版に基づきます。初回観測日は概念の誕生日ではありません。'),...out];
  }
  function relationDirection(r,k){const from=id(r.subject)===k,to=id(r.object)===k;return from&&to?'self':from?'out':'in';}
  function atlas(){
    if(!entities.length)return [heading('知識アトラス',descriptions.atlas),empty()];
    const st=exploreState.atlas;const sorted=entities.slice().sort((a,b)=>title(a).localeCompare(title(b),'ja'));
    const center=atlasRecord(state.center)||sorted.find(r=>(relationsByEntity.get(id(r))||[]).length)||sorted[0];const k=id(center);
    if(st.trail.at(-1)!==k){st.trail.push(k);if(st.trail.length>10)st.trail.shift();st.limits={};}
    const trail=e('div','atlas-trail');trail.setAttribute('aria-label','探索履歴');
    for(const [i,key] of st.trail.entries()){const r=by.get(key);if(!r)continue;const b=explorerButton(title(r),()=>{st.trail=st.trail.slice(0,i+1);go('atlas','',atlasKey(r));});if(i===st.trail.length-1)b.setAttribute('aria-current','location');trail.append(b);}
    const centerHead=add(e('div','atlas-center'),e('div','eyebrow','探索の中心'),e('h2','',title(center)),entityMeta(center),e('p','',center.definition),explorerButton('中心語彙の詳細',()=>select(center)));
    const tools=e('div','explore-tools'), selectLabel=e('label','explore-choice');selectLabel.append(e('span','','中心語彙'));
    const sel=e('select');sel.setAttribute('aria-label','中心語彙');selectLabel.append(sel);
    function refill(){const choices=sorted.filter(r=>matchTerms(r,st.query));if(!choices.some(r=>id(r)===k))choices.unshift(center);sel.replaceChildren();for(const r of choices){const opt=e('option','',title(r)+(id(r)===k?'（中心）':'')+' · '+(entityLabels[r.entity_type]||r.entity_type)+(current.get(r.id)&&id(current.get(r.id))!==id(r)?' · 旧版 第'+r.revision+'版':''));opt.value=atlasKey(r);sel.append(opt);}sel.value=atlasKey(center);}
    refill();sel.addEventListener('change',()=>{filter={a:'',b:''};go('atlas','',sel.value);});
    const all=(relationsByEntity.get(k)||[]).slice().sort((a,b)=>a.relation_type.localeCompare(b.relation_type)||title(a).localeCompare(title(b),'ja'));
    const types=[...new Set(all.map(r=>r.relation_type))].sort().map(t=>[t,relLabels[t]||t]);
    if(filter.a&&!types.some(x=>x[0]===filter.a))filter.a='';
    const result=e('div','atlas-neighborhood');const count=e('p','explore-count');count.setAttribute('role','status');
    function lane(direction,label,list){const box=e('section','atlas-lane');box.append(e('h3','',label+' · '+list.length+'件'));if(!list.length){box.append(e('p','muted','該当する関係なし'));return box;}
      const limit=st.limits[direction]||8;
      for(const r of list.slice(0,limit)){
        const other=by.get(direction==='in'?id(r.subject):id(r.object));const group=atlasTypes.get(other.entity_type)?.id||'other';
        const node=e('div','atlas-neighbor');node.dataset.group=group;node.append(entityMeta(other),explorerButton(title(other),()=>{filter={a:'',b:''};go('atlas','',atlasKey(other));},'explore-title'));
        const relation=add(e('div','atlas-relation'),e('span','',direction==='in'?'相手 → 中心':direction==='out'?'中心 → 相手':'中心 → 中心'),e('strong','',relLabels[r.relation_type]||r.relation_type),e('small','',status(r)+' · '+(r.effective_from||'開始日未確認')+' 〜 '+(r.effective_until||'終了日未確認')),explorerButton('関係の根拠',()=>select(r)));
        box.append(add(e('article','atlas-edge'),node,relation));
      }
      if(list.length>limit)box.append(explorerButton('残り '+(list.length-limit)+'件を表示',()=>{st.limits[direction]=list.length;draw();result.querySelector('h3')?.focus();},'subtle-action'));
      return box;
    }
    function miniMap(ins,outs){
      const wrap=e('section','atlas-map-panel');wrap.append(e('h3','','近傍マップ'));
      const map=e('div','atlas-map');
      function side(direction,list){
        const panel=e('div','atlas-map-side');panel.append(e('small','',direction==='in'?'相手 → 中心':'中心 → 相手'));
        const grouped=new Map();
        for(const r of list){const key=direction==='in'?id(r.subject):id(r.object);if(!grouped.has(key))grouped.set(key,[]);grouped.get(key).push(r);}
        const ordered=[...grouped.entries()].sort((a,b)=>title(by.get(a[0])).localeCompare(title(by.get(b[0])),'ja'));
        for(const [key,records] of ordered.slice(0,4)){
          const r=by.get(key);const node=e('div','atlas-map-node');node.dataset.group=atlasTypes.get(r.entity_type)?.id||'other';
          const types=[...new Set(records.map(x=>relLabels[x.relation_type]||x.relation_type))].join(' / ');
          const link=explorerButton(title(r),()=>{filter={a:'',b:''};go('atlas','',atlasKey(r));},'atlas-map-name');
          node.append(link,e('small','',entityLabels[r.entity_type]||r.entity_type));
          const edge=add(e('div','atlas-map-line'),e('span','',types),e('span','atlas-map-arrow','→'));
          panel.append(direction==='in'?add(e('div','atlas-map-row incoming'),node,edge):add(e('div','atlas-map-row outgoing'),edge,node));
        }
        if(!ordered.length)panel.append(e('p','muted','関係なし'));
        if(ordered.length>4)panel.append(e('small','','ほか '+(ordered.length-4)+'語彙（下の関係一覧へ）'));
        return panel;
      }
      const middle=add(e('div','atlas-map-center'),e('small','','中心'),e('strong','',title(center)));
      map.append(side('in',ins),middle,side('out',outs));wrap.append(map,e('p','notice-text','各方向4語彙までを名称順で表示。関係の全件・有効期間・根拠は下の一覧へ。'));return wrap;
    }
    function draw(){
      const list=all.filter(r=>(!filter.a||r.relation_type===filter.a)&&(!filter.b||relationDirection(r,k)===filter.b));
      count.textContent='表示対象 '+list.length+' / '+all.length+' 関係';
      const ins=list.filter(r=>relationDirection(r,k)==='in'),outs=list.filter(r=>relationDirection(r,k)==='out'),self=list.filter(r=>relationDirection(r,k)==='self');
      const lanes=e('div','atlas-lanes');
      if(!filter.b||filter.b==='in')lanes.append(lane('in','中心が対象',ins));
      if(!filter.b||filter.b==='out')lanes.append(lane('out','中心が主体',outs));
      if(self.length)lanes.append(lane('self','自己関係',self));
      result.replaceChildren();if(ins.length||outs.length)result.append(miniMap(ins,outs));
      result.append(e('h2','atlas-list-heading','関係一覧'),lanes);
      if(!list.length)result.append(empty('この版・条件の登録済み関係はありません。'));
    }
    tools.append(localSearch('中心語彙を検索',st.query,q=>{st.query=q;refill();}),selectLabel,choice('関係の種類',[['','すべて'],...types],filter.a,v=>{filter.a=v;st.limits={};draw();}),choice('記録方向',[['','すべて'],['in','中心が対象'],['out','中心が主体'],['self','自己関係']],filter.b,v=>{filter.b=v;st.limits={};draw();}));
    draw();return [heading('知識アトラス','中心の語彙から、型・方向・根拠のある関係を探索する。'),tools,add(e('div','atlas-history'),e('small','','探索履歴（この閲覧中）'),trail),centerHead,count,e('p','notice-text','矢印は記録された主体→対象の向きです。関連・協業などの対称的な関係の因果方向や強さを示しません。色は相手の型です。旧版の関係を新版へ推測で接続しません。'),result];
  }
  function figures(){
    const st=exploreState.figures,all=rows.filter(r=>r.type==='figure');
    const kinds=[...new Set(all.map(r=>r.figure_kind))].sort().map(k=>[k,figureTypeLabels[k]||k]);
    const ev=[...new Set(all.map(r=>r.evidence_type))].sort().map(k=>[k,figureKinds[k]||k]);
    const out=collection({settings:st,searchLabel:'図解を検索',size:12,
      controls:draw=>[choice('図解の種類',[['','すべて'],...kinds],filter.a,v=>{filter.a=v;draw();}),choice('根拠の種類',[['','すべて'],...ev],filter.b,v=>{filter.b=v;draw();})],
      list:()=>all.filter(r=>matchTerms(r,st.query)&&(!filter.a||r.figure_kind===filter.a)&&(!filter.b||r.evidence_type===filter.b)).sort(sortRecent),render:data=>{const root=e('div','figure-catalog');for(const r of data){const item=e('article','card figure-entry');const img=figImage(r);const open=explorerButton(r.title,()=>select(r),'explore-title');open.dataset.record=id(r);if(img)item.append(add(e('figure','figure-thumbnail'),img));item.append(add(e('div','explore-meta'),categoryTag(figureTypeLabels[r.figure_kind]||r.figure_kind),e('span','figure-evidence',figureKinds[r.evidence_type]||r.evidence_type),statusMark(r)),open,e('p','',r.message));root.append(item);}return root;}});
    return [heading('図解ライブラリ','図の種類・根拠・内容から図版を探し、原寸・出典・再利用形式を確認する。'),...out];
  }
  function radar(){const cats=new Map();for(const r of entities)for(const c of new Set(r.categories||[]))cats.set(c,(cats.get(c)||0)+1);const vals=[...cats].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));const max=Math.max(1,...vals.map(x=>x[1]));const bar=e('div','bars');for(const [name,count] of vals){const x=e('div','bar-row');const g=svg('svg',{viewBox:'0 0 100 14',preserveAspectRatio:'none','aria-hidden':'true'});g.append(svg('rect',{width:100,height:14,rx:2,fill:'var(--color-pale-slate)'}),svg('rect',{width:count/max*100,height:14,rx:2,fill:'var(--ui-primary)'}));x.append(button(name,()=>{goFiltered('lexicon','',name);},''),g,e('strong','',count));bar.append(x);}return [heading('観測分布',descriptions.radar),panel('技術カテゴリ別 Entity 数',vals.length?bar:empty(),e('p','notice-text','多重分類のため合計は全語彙数と一致しません。未収録の技術を低評価とは扱いません。')),panel('出来事の分布',monthChart())];}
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
      const head=e('thead'),labelHead=e('th','','項目'),valueHead=e('th','','値（'+r.unit+'）');labelHead.scope=valueHead.scope='col';head.append(add(e('tr'),labelHead,valueHead));table.append(head);
      const body=e('tbody');for(const x of r.data){const name=e('th','',x.label);name.scope='row';body.append(add(e('tr'),name,e('td','',String(x.value))));}
      table.append(body);wrap.append(table);
    }else{
      const nodes=new Map((r.nodes||[]).map(n=>[n.id,n.label]));
      const list=e('ul','figure-relations');
      for(const n of r.nodes||[])list.append(e('li','',n.label+' · '+(d.presentation.figure_labels.roles[n.role]||n.role)));
      const edges=e('ul','figure-relations');
      for(const ed of r.edges||[])edges.append(e('li','',(nodes.get(ed.from)||ed.from)+(['correlation','association','comparison'].includes(ed.relation)?' — ':' → ')+(nodes.get(ed.to)||ed.to)+' · '+(d.presentation.figure_labels.relations[ed.relation]||ed.relation)+(ed.label?' / '+ed.label:'')));
      wrap.append(e('h4','','構成要素'),list,e('h4','','関係（記録された方向・型）'),edges);
    }
    return wrap;
  }
  // The article already provides inline evidence and a detail action for each
  // rendered figure. Keep one closed index for intentional cross-checking.
  function readerEvidence(r,numbers,shownFigures){
    const extra=(direct.get(id(r))||[]).filter(k=>!numbers.has(k)&&!shownFigures.has(k)&&by.get(k)?.type!=='source');
    const sources=ancestry(id(r)).filter(k=>by.get(k)?.type==='source'&&!numbers.has(k));
    const groups=[
      {label:'番号付き参照',cls:'reader-refs',items:[...numbers],ordered:true},
      {label:'その他の参照',cls:'reader-extra-refs',items:extra.map(k=>[k,null])},
      {label:'出典',cls:'reader-sources',items:sources.map(k=>[k,null])}
    ].filter(g=>g.items.length);
    if(!groups.length)return null;
    const details=e('details','reader-disclosure reader-evidence');details.id='reader-evidence';
    const summary=e('summary','','参照・出典');summary.id='reader-evidence-summary';
    details.append(summary);
    const body=e('div','reader-evidence-body');
    for(const group of groups){
      const list=e(group.ordered?'ol':'ul',group.cls);
      for(const [key,number] of group.items){
        const ref=by.get(key);if(!ref)continue;
        const li=e('li','evidence-entry');li.dataset.record=key;
        if(number!==null)li.value=number;
        li.append(button(title(ref),()=>select(ref),'reference-title'),
                  add(e('span','ref-meta'),e('span','muted','第'+ref.revision+'版'),statusMark(ref)));
        // A directly cited Source belongs to the numbered list only; the same
        // entry also exposes its publisher, kind and external original.
        if(ref.type==='source'){
          const kind=ref.source_kind==='primary'?'一次情報':'二次情報';
          li.append(add(e('div','reader-source-meta'),e('small','',[kind,ref.publisher,ref.published_on||'日付未確認'].filter(Boolean).join(' · ')),
                        external(ref.url,'情報源を開く')));
        }
        list.append(li);
      }
      if(groups.length>1)body.append(e('h3','evidence-group-title',group.label));
      body.append(list);
    }
    details.append(body);return details;
  }
  function readerView(r){
    const article=e('article','reader-article');article.dataset.record=id(r);
    article.setAttribute('aria-labelledby','reader-title');
    const controls=e('div','reader-controls');
    controls.append(profileLabel(r.profile));
    const header=e('header','reader-header');
    const h=e('h1','reader-title',title(r));h.id='reader-title';
    const defaults=d.presentation.reader_defaults[r.profile];
    let budget='';
    if(defaults?.time_minutes_min)budget=defaults.time_minutes_min+'分以上';
    else if(Array.isArray(defaults?.time_minutes))budget=defaults.time_minutes.join('〜')+'分';
    else if(defaults?.time_minutes)budget=defaults.time_minutes+'分';
    const metadata=[periodLabel(r),statusMark(r)];
    if(budget)metadata.push(e('span','reading-budget','設計上の読了目安 '+budget));
    header.append(controls,h,add(e('div','reader-meta'),metadata));
    if(d.preview)header.append(e('p','notice-text',document.querySelector('.mode-label').textContent));
    if(d.stale.includes(id(r)))header.append(e('p','warn','参照先に新しい版があります。内容の再評価が必要です。'));
    if(current.get(r.id)?.revision!==r.revision)header.append(e('p','warn','このレポートは旧版です。参照時点を保持しています。'));
    article.append(header);
    const numbers=new Map(),shownFigures=new Set();
    function reference(x){
      const k=id(x);
      if(!by.has(k))return null;
      if(!numbers.has(k))numbers.set(k,numbers.size+1);
      const b=button('['+numbers.get(k)+']',()=>select(by.get(k)),'citation-marker');
      b.setAttribute('aria-label','参照 '+numbers.get(k)+'：'+title(by.get(k))+'（第'+by.get(k).revision+'版）');
      b.title=title(by.get(k));b.dataset.record=k;return b;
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
      shownFigures.add(id(f));
      const fig=e('figure','reader-figure');
      fig.dataset.figure=id(f);
      const cap=e('figcaption','reader-figcaption');
      cap.append(e('strong','','Fig.'+String(figureIndex.get(id(x))).padStart(2,'0')+'　'+f.title),
                 e('span','figure-evidence',figureKinds[f.evidence_type]||f.evidence_type),e('p','',f.caption));
      if(f.evaluation_conditions)cap.append(e('p','figure-condition','評価条件：'+f.evaluation_conditions));
      const refs=citations(f.refs||[]);if(refs)cap.append(refs);
      const links=e('div','reader-figure-actions');
      const a=labeled(e('a'),'download','SVGを保存');a.href=asset.svg;a.download=id(f)+'.svg';links.append(a);
      if(asset.png){const p=labeled(e('a'),'download','PNGを保存');p.href=asset.png;p.download=id(f)+'.png';links.append(p);}
      links.append(button('図版の詳細',()=>select(f),'subtle-action'));
      // Keep the title, evidence and conditions before the drawing. The
      // viewport toggles overview/native without duplicating the SVG.
      fig.append(cap,figureDisplay(f),links,figureText(f));return fig;
    }
    const toc=e('details','reader-toc reader-contents');
    toc.append(e('summary','','記事の目次'));
    const tocNav=e('nav');tocNav.setAttribute('aria-label','記事の目次');
    const ol=e('ol','');const sections=[];
    function targetButton(label,target){
      return button(label,()=>{
        readerJump(target);
      },'toc-link');
    }
    for(let i=0;i<r.sections.length;i++){
      const s=r.sections[i],section=e('section','reader-section');
      const titleEl=e('h2','',s.heading);titleEl.id='reader-section-'+i;section.append(titleEl);
      ol.append(add(e('li'),targetButton(s.heading,titleEl.id)));
      // Keep each original paragraph and its exact references. Label only the
      // start of a contiguous semantic run; a new section always starts a run.
      let run=null,previousKind=null;
      for(const [blockIndex,b] of s.blocks.entries()){
        if(!run||previousKind!==b.kind){
          const label=labeled(e('div','reader-kind'),glyphs[b.kind]?b.kind:'context',kindLabels[b.kind]||b.kind);
          label.id='reader-kind-'+i+'-'+blockIndex;
          run=e('div','reader-kind-group');run.dataset.kind=b.kind;
          run.setAttribute('role','group');run.setAttribute('aria-labelledby',label.id);
          run.append(label);section.append(run);previousKind=b.kind;
        }
        const blockEl=e('div','reader-block');
        blockEl.dataset.kind=b.kind;
        const text=e('p','reader-paragraph',b.text);const refs=citations(b.refs);
        if(refs)text.append(document.createTextNode(' '),refs);
        blockEl.append(text);run.append(blockEl);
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
    // Do not create reference numbers that never appear in the article.
    tocNav.append(ol);toc.append(tocNav);article.append(toc,...sections);
    const evidence=readerEvidence(r,numbers,shownFigures);
    if(evidence)article.append(evidence);
    const revisions=d.records.filter(x=>x.id===r.id&&x.revision!==r.revision);
    const backlinks=reverse.get(id(r))||[];
    if(revisions.length||backlinks.length){
      const related=add(e('details','reader-disclosure reader-related'),e('summary','','他の版・関連知識'));
      if(revisions.length)related.append(e('h3','','他の版'),add(e('div','ref-list'),revisions.map(refLink)));
      if(backlinks.length)related.append(e('h3','','この版を参照する知識'),add(e('div','ref-list'),backlinks.map(refLink)));
      article.append(related);
    }
    return article;
  }
  function readerJump(target){
    const el=$(target);
    if(el){if(el.tagName!=='SUMMARY')el.tabIndex=-1;el.focus({preventScroll:true});const bar=$('content').querySelector('.reader-toolbar');const offset=(bar?.getBoundingClientRect().height||0)+12;window.scrollTo(0,Math.max(0,window.scrollY+el.getBoundingClientRect().top-offset));}
  }
  function syncReaderNavigation(){
    document.querySelector('.shell').classList.toggle('reading-focus',!!readerProduct()&&!readerNavigation);
    const toggle=$('reader-nav-toggle');
    if(toggle){labeled(toggle,readerNavigation?'book':'menu',readerNavigation?'精読モード':'探索メニュー');toggle.setAttribute('aria-expanded',String(readerNavigation));}
  }
  function readerToolbar(r,hasEvidence){
    const bar=e('div','reader-toolbar');bar.setAttribute('role','region');bar.setAttribute('aria-label','精読ツール');
    const back=labeled(button('',closeReader,'reader-back'),'back','一覧に戻る');
    const nav=button('探索メニュー',()=>{readerNavigation=!readerNavigation;syncReaderNavigation();if(readerNavigation&&window.innerWidth<=860)setMenu(true);else if(!readerNavigation)setMenu(false);},'reader-tool');
    labeled(nav,'menu','探索メニュー');nav.id='reader-nav-toggle';nav.setAttribute('aria-controls','nav');nav.setAttribute('aria-expanded',String(readerNavigation));
    const chapters=e('select','reader-chapter-select');chapters.setAttribute('aria-label','章へ移動');
    const choices=[['','目次・章へ移動'],['reader-title','冒頭'],...r.sections.map((s,i)=>['reader-section-'+i,s.heading])];
    if(r.figure_refs.some(x=>(d.presentation.figure_placements[id(r)]||{})[id(x)]===undefined))choices.push(['reader-appendix','図版']);
    for(const [key,label] of choices){const o=e('option','',label);o.value=key;chapters.append(o);}
    chapters.addEventListener('change',()=>{if(chapters.value)readerJump(chapters.value);chapters.value='';});
    const refs=hasEvidence?labeled(button('',()=>{const details=$('reader-evidence');if(details){details.open=true;readerJump('reader-evidence-summary');}},'reader-tool reader-evidence-jump'),'link','参照・出典'):null;
    if(refs)refs.setAttribute('aria-controls','reader-evidence');
    bar.append(add(e('div','reader-toolbar-start'),back,nav),add(e('div','reader-toolbar-tools'),chapters,refs));return bar;
  }
  function renderContent(){
    const root=$('content'),product=readerProduct();
    root.classList.toggle('reader-content',!!product);
    if(product){const article=readerView(product);root.replaceChildren(readerToolbar(product,!!article.querySelector('#reader-evidence')),article);}
    else root.replaceChildren(...renderers[state.view]().filter(Boolean));
    pruneFigureFrames();syncReaderNavigation();
  }
  function refLink(r){return add(button('',()=>select(r),'ref-link'),e('span','',title(r)),add(e('span','ref-meta'),e('span','muted','第'+r.revision+'版'),statusMark(r)));}
  function refsBlock(name,refs){const arr=[...new Set(refs)].map(k=>by.get(k)).filter(Boolean);return arr.length?block(name,add(e('div','ref-list'),arr.map(refLink))):null;}
  function block(name,...nodes){return add(e('section','detail-block'),e('h3','',name),nodes);}
  const paragraph=(s)=>e('p','',s||'未確認');
  function ancestry(k){const visited=new Set(),todo=[...(direct.get(k)||[])];while(todo.length){const x=todo.pop();if(visited.has(x))continue;visited.add(x);todo.push(...(direct.get(x)||[]));}return [...visited];}
  function external(url,label){try{const u=new URL(url);if(!['https:','http:'].includes(u.protocol))return null;const a=e('a','source-link',label||url);a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';a.append(document.createTextNode(' '),glyph('external'));return a;}catch{return null;}}
  function evidenceBlocks(r){return (r.evidence||[]).map(ev=>block('出典箇所',paragraph(ev.locator),paragraph(ev.support),by.has(id(ev.source))?refLink(by.get(id(ev.source))):null));}
  function figureBlock(r){
    const f=d.figures[id(r)];if(!f)return null;
    const fig=e('figure');
    const cap=add(e('figcaption'),e('span','figure-evidence',figureKinds[r.evidence_type]||r.evidence_type),e('p','',r.caption));
    if(r.evaluation_conditions)cap.append(e('p','figure-condition','評価条件：'+r.evaluation_conditions));
    fig.append(cap,figureDisplay(r));
    const links=e('div','explore-related');const a=labeled(e('a','action'),'download','SVG 保存');a.href=f.svg;a.download=id(r)+'.svg';links.append(a);
    if(f.png){const p=labeled(e('a','action'),'download','PNG 保存');p.href=f.png;p.download=id(r)+'.png';links.append(p);}
    return block('図解',fig,links,figureText(r));
  }
  function renderDetail(){const root=$('detail');const product=readerProduct();const r=by.get(product?state.inspect:state.record);const workspace=root.parentElement;workspace.classList.toggle('reader-open',!!product);workspace.classList.toggle('reader-inspecting',!!product&&!!r);root.replaceChildren();pruneFigureFrames();root.hidden=!r;if(!r)return;const close=button('×',()=>product?closeInspector():go(state.view,'',state.center),'');labeled(close,'close','詳細を閉じる',{only:true});root.append(add(e('div','detail-top'),e('span','eyebrow',typeLabels[r.type]),close));const b=e('div','detail-body');b.append(add(e('div','detail-title'),e('h2','',title(r)),add(e('div','record-meta'),r.entity_type?entityTypeMark(r):r.profile?profileLabel(r.profile):null,statusMark(r),e('span','muted','第'+r.revision+'版'))));if(d.stale.includes(id(r)))b.append(e('p','warn','参照先に新しい版があります。内容を再評価してください。'));if(current.get(r.id)&&current.get(r.id).revision!==r.revision)b.append(e('p','warn','この記録は旧版です。参照時点を保持しています。'));switch(r.type){case 'entity':b.append(block('定義',paragraph(r.definition),r.name_ja?paragraph(r.name_ja):null,tags(...(r.aliases||[])),categoryTags(r.categories),validViews.has('atlas')?validViews.has('atlas')?button('関係図で探索',()=>openAtlas(r)):null:null),block('識別情報',...(r.identity_uris||[]).map(u=>external(u,u)),paragraph(`初回観測: ${r.first_observed_on} / 最終確認: ${r.last_reviewed_on||'未確認'}`)));break;case 'product':b.append(block('対象期間',paragraph(`${r.period.start} 〜 ${r.period.end}`)));for(const s of r.sections){const body=block(s.heading);for(const item of s.blocks){body.append(e('div',`kind ${item.kind}`,{fact:'事実',analysis:'考察',hypothesis:'仮説',action:'行動案',context:'背景'}[item.kind]||item.kind),paragraph(item.text));if(item.refs.length)body.append(add(e('div','ref-list'),item.refs.map(x=>by.get(id(x))).filter(Boolean).map(refLink)));}b.append(body);}for(const f of r.figure_refs){const fr=by.get(id(f));if(fr)b.append(figureBlock(fr));}break;case 'event':b.append(block('出来事',paragraph(r.summary),paragraph(`発生日: ${r.occurred_on||'未確認'} / 発表日: ${r.published_on||'未確認'} / 観測日: ${r.observed_on}`),tags(r.event_kind)));break;case 'claim':b.append(block('主張',paragraph(r.statement)),block('評価・確認条件',paragraph(r.conditions),tags(r.claim_kind)));break;case 'source':b.append(block('情報源',external(r.url,r.url),paragraph(`${r.publisher} / ${r.source_kind} / 発表日 ${r.published_on||'未確認'} / 取得日 ${r.retrieved_on}`),r.notes?paragraph(r.notes):null));break;case 'relation':b.append(block('関係',paragraph(`${relLabels[r.relation_type]||r.relation_type} (${r.relation_type})`),refLink(by.get(id(r.subject))),e('small','','→'),refLink(by.get(id(r.object))),paragraph(`有効期間: ${r.effective_from||'未確認'} 〜 ${r.effective_until||'未確認'}`)));break;case 'hypothesis':b.append(block('仮説',paragraph(r.statement)),block('検証方法',paragraph(r.test_plan)),block('反証条件',paragraph(r.refutation_condition)));{const a=refsBlock('支持する根拠',r.support_refs.map(id)),c=refsBlock('反証する根拠',r.counterevidence_refs.map(id));if(a)b.append(a);if(c)b.append(c);}break;case 'insight':b.append(block('解釈',paragraph(r.interpretation)),block('限界',paragraph(r.limitations)));break;case 'figure':b.append(figureBlock(r));break;case 'candidate':b.append(block('未確定語彙',paragraph(r.raw_term),paragraph(r.context),paragraph(r.proposed_type)));break;default:break;}
    b.append(...evidenceBlocks(r));const directBlock=refsBlock('直接参照',direct.get(id(r))||[]);if(directBlock)b.append(directBlock);const sources=ancestry(id(r)).filter(k=>by.get(k)?.type==='source');const src=refsBlock('根拠資料（参照を遡る）',sources);if(src)b.append(src);const backlinks=refsBlock('この版を参照する知識',(reverse.get(id(r))||[]).map(id));if(backlinks)b.append(backlinks);if(r.type==='entity'){const es=eventByEntity.get(id(r))||[];const recent=refsBlock('関連する出来事',es.map(id));if(recent)b.append(recent);const claims=new Set(es.flatMap(x=>x.claim_refs.map(id)));const linked=products.filter(p=>(direct.get(id(p))||[]).some(k=>claims.has(k)));const lr=refsBlock('関連レポート（同じ主張を参照）',linked.map(id));if(lr)b.append(lr);}const revisions=refsBlock('他の版',d.records.filter(x=>x.id===r.id&&x.revision!==r.revision).map(id));if(revisions)b.append(revisions);
    root.append(b);root.scrollTop=0;
  }
  function render(){nav();renderContent();renderDetail();}
  $('snapshot').textContent=d.as_of?'記録基準日 '+d.as_of:'閲覧可能な知識なし';
  document.querySelector('.search-field > svg')?.replaceWith(glyph('search'));
  labeled($('clear-search'),'close','検索をクリア',{only:true});
  labeled($('nav-toggle'),'menu','メニュー');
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
