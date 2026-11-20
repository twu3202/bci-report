import data from '../data/mvp.json';
type Track=typeof data.tracks[number];
type Row=Track['rows'][number];
const $=<T extends HTMLElement=HTMLElement>(s:string)=>document.querySelector<T>(s)!;
const esc=(s:unknown)=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]!));
let track:Track=data.tracks[0];
/* Warm series, deliberately with no blue in it: slate blue is reserved for the
   chance reference line, which must never read as one more model. Neighbours
   differ in lightness as well as hue (the fifth was a second rust, the sixth an
   olive that a deuteranope sees as the teal), and the legend is numbered, so
   the colour is never the only link between a mark and its name. Kept in step
   with the .legend i.sN swatches in generated.css. */
const colors=['#b3450e','#1f6f63','#8a6d1f','#7a4a8c','#3b3029','#b5487a','#5c7a2e','#6b3f5e'];
const FAM_COLOR:Record<string,string>={foundation:'#b3450e',small:'#24685b',classical:'#5d4f43'};
const CHANCE_LINE='#2c5d75';
const colorOf=(family:string)=>FAM_COLOR[family]??FAM_COLOR.classical;
const clamp=(v:number,lo:number,hi:number)=>Math.max(lo,Math.min(hi,v));
const trunc=(s:string,max:number)=>s.length>max?s.slice(0,max-1)+'…':s;
const pct=(v:number)=>v.toFixed(1)+'%';

/* Interface strings this script generates. It cannot import src/data/i18n.ts:
   check-workbench.mjs runs it in a vm with only its `import data` line removed,
   so the table lives here. Protocol titles are NOT duplicated — they are read
   back from the server-rendered tab buttons, which i18n.ts already localised.
   The page's <html lang> picks the table; anything else (including the test's
   DOM double, which has no documentElement) falls back to English. */
const LANG=((document as Document & {documentElement?:{lang?:string}}).documentElement?.lang??'').startsWith('zh')?'zh':'en';
/* Release prose stays English on the Chinese page. The server marks it
   lang="en"; render() replaces that markup, so it has to mark it again, or a
   screen reader reads English in a Chinese voice after the first paint. */
const EN=LANG==='zh'?' lang="en"':'';
const S={
  en:{subjects:' subjects',rights:'Aggregate research results',secondaryUp:'Secondary metric ↑',secondaryDown:'Secondary metric ↓',
      empty:'No evaluated models from this family in this track. Try another family.',noResults:'No results to display',
      licence:'Licence: ',licenceLink:'Licence ↗',
      tradeoffTitle:'Detection meets reliability',accuracyTitle:'Accuracy by configuration',
      tradeoffNote:'Upper left is better. Always abstaining also yields zero false activations, so detection must be read alongside them.',
      accuracyNote:'Subject-mean balanced accuracy. Error bars show descriptive 95% intervals where available.',
      chanceLine:(c:number)=>' The dashed line marks the '+c+'% chance level for this task.',chanceSee:' See the protocol for chance level.',
      chartLabel:(y:string,x:string)=>y+' and '+x+' chart',tip:(n:string,v:string)=>n+': '+v,
      tipTradeoff:(n:string,d:string,f:string)=>n+': detection '+d+', false activation '+f,
      axisFa:'Idle false activation rate →',axisDetect:'Command detection % ↑',axisBa:'Balanced accuracy % ↑',axisOrder:'Configurations follow legend order',
      atOrBelow:(c:number)=>'At or below the '+c+'% chance level',reaches:(c:number)=>'Interval reaches the '+c+'% chance level',
      seed:(w:string,n:number,lo:string,hi:string,m:string)=>'Single seed — the '+w+' of '+n+' runs ('+lo+'–'+hi+'%, mean '+m+'%)',
      seedWord:{highest:'highest',lowest:'lowest',middle:'middle'} as Record<string,string>,
      abstained:(a:number,n:number)=>a+' of '+n+' participants always abstained',
      scopeTail:(w:string)=>' On this metric the retained seed is also the '+w+' of the three; the seed was fixed and audited before the other two were run.',
      protocol:' · Protocol',stageSum:'Scoring stage sum',seconds:' seconds',accel:' · may include accelerator waiting',stability:'Configuration stability',
      release:'Dataset release: ',protocolId:'Protocol: ',audit:'Audit record SHA256: ',scope:'Source and permitted scope',
      dlProtocol:'Download protocol · JSON ↓',original:'Original dataset ↗',participants:' participants',
      abstainNote:(n:number,a:number)=>'Of '+n+' participants, '+a+' selected an always-abstain threshold on calibration data. Their test trials remain in the denominator.',
      cohortOnly:'Only cohort aggregates are shared. Individual scores, recordings and predictions remain local.',
      privacy:'Privacy',privacyNote:'Only cohort aggregates are published here: no recording, no participant identifier, no per-person score.',
      privacyLink:'The full review note is in the protocol JSON ↓',register:'Public-data register note',
      consentCaveat:{'sleep-scalp':'According to the 2025 data descriptor, the informed consent form did not mention publication, and before release the GDPR office of Region Midt judged the data fully anonymised: consent covered the study, and the public release rests on that anonymisation judgement.'} as Record<string,string>,
      metric:{} as Record<string,string>,
      fmGroup:(n:number,notRun=0)=>n+' further foundation encoders, frozen'+(notRun?' · '+notRun+' not run on this protocol':''),fmGroupLink:'Every row with its footnote →',
      fmInterval:(lo:string,hi:string)=>'Descriptive 95% interval: '+lo+'–'+hi+'%',fmF1:'Mean across held-out participants',
      fmDetected:(d:number,n:number)=>d+' of '+n+' commands',fmIdle:(f:number,n:number)=>f+' of '+n+' idle trials',
      fmNotRun:'Not run',fmNotPublished:'not published',fmExposed:'In the authors’ pretraining list',fmUnknown:'Exposure unknown',
      fmResearchUse:'Model card: research use only, not for diagnosis or clinical use.',
      fmAblationReference:'matrix row above',fmSource:'source ↗',fmMethod:'Model page →',fmCsv:'Foundation-encoder rows · CSV ↓',
      fmExposureLabel:'Pretraining exposure: ',fmFootnote:'Row footnote: ',fmLicence:'Weights licence: ',fmVersion:'Model version: ',
      fmFrozen:'Frozen probe: the published recipe with only the encoder swapped.',
      eegptGroup:'EEGPT, frozen · the same runs as the published LaBraM and CBraMod rows',eegptGroupIdle:'EEGPT, frozen · the same run as the published LaBraM row',eegptGroupLink:'Its row with its footnotes →',
      eegptFootnotes:'Footnotes: ',eegptJson:'EEGPT’s cells · JSON ↓',
      eegptFrozen:'Frozen probe: the same runs as the published LaBraM and CBraMod rows, with only the encoder swapped.',
      eegptFrozenIdle:'Frozen probe: the same run as the published LaBraM row, with only the encoder swapped.',
      coreRecipe:'Recipe: ',coreBackend:'Hardware: ',coreRelease:'Release: ',coreRows:'How these rows were run →',coreNoTime:'Scoring time is not recorded for these rows.',
      stop:'. ',coreExposureLead:'LaBraM and CBraMod: ',coreExposureTail:'Absence from a list is not proof that the recordings were never seen. The released sentence above predates this check.',
      famFoundation:'Foundation model',famSmall:'Compact model',famClassical:'Classical method',
      frozenEncoders:'Frozen encoders',chanceShort:(c:number)=>'Chance '+c+'%',
      tipInterval:(n:string,v:string,lo:string,hi:string)=>n+': '+v+' (95% interval '+lo+'–'+hi+')',
      matrixShown:(shown:number,total:number)=>'Showing '+shown+' of '+total+' methods'},
  zh:{subjects:' 名被试',rights:'聚合研究结果',secondaryUp:'次指标 ↑',secondaryDown:'次指标 ↓',
      empty:'该协议下没有这一类别的已评测模型。请换一个类别。',noResults:'无可显示的结果',
      licence:'许可：',licenceLink:'许可 ↗',
      tradeoffTitle:'检出率与可靠性',accuracyTitle:'各配置的准确率',
      tradeoffNote:'越靠左上越好。始终拒识也能得到零误触发，所以检出率必须和误触发率一起读。',
      accuracyNote:'被试平均平衡准确率。误差线在有数据时表示描述性 95% 区间。',
      chanceLine:(c:number)=>'虚线标出本任务 '+c+'% 的随机水平。',chanceSee:'随机水平见协议说明。',
      chartLabel:(y:string,x:string)=>y+'与'+x+'图',tip:(n:string,v:string)=>n+'：'+v,
      tipTradeoff:(n:string,d:string,f:string)=>n+'：检出率 '+d+'，误触发率 '+f,
      axisFa:'空闲误触发率 →',axisDetect:'指令检出率 % ↑',axisBa:'平衡准确率 % ↑',axisOrder:'配置按图例顺序排列',
      atOrBelow:(c:number)=>'不高于 '+c+'% 随机水平',reaches:(c:number)=>'区间触及 '+c+'% 随机水平',
      seed:(w:string,n:number,lo:string,hi:string,m:string)=>'仅单个随机种子——为 '+n+' 次运行中'+w+'（'+lo+'–'+hi+'%，均值 '+m+'%）',
      seedWord:{highest:'最高的一次',lowest:'最低的一次',middle:'居中的一次'} as Record<string,string>,
      abstained:(a:number,n:number)=>n+' 名被试中有 '+a+' 名始终拒识',
      scopeTail:(w:string)=>' 在这个指标上，保留的种子也是三次中'+w+'；该种子在另外两次运行之前就已固定并审计。',
      protocol:' · 协议',stageSum:'评分阶段总耗时',seconds:' 秒',accel:' · 可能含加速器等待',stability:'配置稳定性',
      release:'数据集版本：',protocolId:'协议：',audit:'审计记录 SHA256：',scope:'来源与许可范围',
      dlProtocol:'下载协议 · JSON ↓',original:'原始数据集 ↗',participants:' 名被试',
      abstainNote:(n:number,a:number)=>n+' 名被试中，有 '+a+' 名在校准数据上选择了始终拒识的阈值。他们的测试试次仍计入分母。',
      cohortOnly:'只公开队列级聚合结果。个体分数、记录与预测均保留在本地。',
      privacy:'隐私',privacyNote:'这里只发布队列级聚合结果：不发布任何记录、被试编号或逐人分数。',
      privacyLink:'完整的审查说明在协议 JSON 中 ↓',register:'公开数据登记说明',
      consentCaveat:{'sleep-scalp':'据 2025 年的数据描述论文，知情同意书没有提到公开发布；发布前，Region Midt（丹麦中部大区）的 GDPR 办公室判定这些数据已完全匿名化：同意书覆盖的是研究本身，公开发布依据的是这一匿名化判定。'} as Record<string,string>,
      metric:{'Balanced accuracy':'平衡准确率','Command detection ≤3s':'指令检出率 ≤3 秒','Idle false activation':'空闲误触发率','Macro F1':'宏平均 F1'} as Record<string,string>,
      fmGroup:(n:number,notRun=0)=>'另外 '+n+' 个基础模型编码器（冻结）'+(notRun?'，其中 '+notRun+' 个在这个协议上未运行':''),fmGroupLink:'每一行及其脚注 →',
      fmInterval:(lo:string,hi:string)=>'描述性 95% 区间：'+lo+'–'+hi+'%',fmF1:'各留出被试的均值',
      fmDetected:(d:number,n:number)=>'检出 '+d+' / '+n+' 条指令',fmIdle:(f:number,n:number)=>'误触发 '+f+' / '+n+' 个空闲试次',
      fmNotRun:'未运行',fmNotPublished:'不发布',fmExposed:'在作者的预训练清单中',fmUnknown:'是否出现在预训练数据中：未知',
      fmResearchUse:'模型卡：仅供研究使用，不可用于诊断或临床。',
      fmAblationReference:'即上表中的那一行',fmSource:'来源 ↗',fmMethod:'模型页面 →',fmCsv:'基础模型编码器各行 · CSV ↓',
      fmExposureLabel:'是否出现在预训练数据中：',fmFootnote:'该行脚注：',fmLicence:'权重许可：',fmVersion:'模型版本：',
      fmFrozen:'冻结探针：沿用已发布的方案，只替换编码器。',
      eegptGroup:'EEGPT（冻结）· 与已发布的 LaBraM、CBraMod 各行出自同一批运行',eegptGroupIdle:'EEGPT（冻结）· 与已发布的 LaBraM 一行出自同一次运行',eegptGroupLink:'这一行及其脚注 →',
      eegptFootnotes:'脚注：',eegptJson:'EEGPT 各单元格 · JSON ↓',
      eegptFrozen:'冻结探针：与已发布的 LaBraM、CBraMod 各行出自同一批运行，只替换编码器。',
      eegptFrozenIdle:'冻结探针：与已发布的 LaBraM 一行出自同一次运行，只替换编码器。',
      coreRecipe:'方案：',coreBackend:'硬件：',coreRelease:'发布：',coreRows:'这些行的运行方式 →',coreNoTime:'这些行不记录评分耗时。',
      stop:'。',coreExposureLead:'LaBraM 与 CBraMod：',coreExposureTail:'不在清单中并不证明这些记录从未被模型见过。上面那句话来自已发布的协议文件，早于这次核查。',
      famFoundation:'基础模型',famSmall:'轻量模型',famClassical:'经典方法',
      frozenEncoders:'冻结编码器',chanceShort:(c:number)=>'随机 '+c+'%',
      tipInterval:(n:string,v:string,lo:string,hi:string)=>n+'：'+v+'（95% 区间 '+lo+'–'+hi+'）',
      matrixShown:(shown:number,total:number)=>'当前显示 '+shown+' / '+total+' 种方法'},
}[LANG];
const metric=(label:string)=>S.metric[label]??label;
/* The v9 foundation-model rows (2026-10-04). The page embeds them as JSON
   (#fm-rows, written by index.astro from the served per-protocol CSVs, with the
   prose already in the page's language), so this script needs no second import
   and check-workbench.mjs can hand its DOM double the same JSON it reads from
   dist/. They are stacked under the core rows, never merged into mvp.json:
   their own group, sorted within it, with the chance flags the core rows carry
   and the owner's sourced pretraining-exposure statement. */
type FmRow={id:string;name:string;panel:string;href:string;mode:string;channels:number;subjects:number|null;y:number|null;interval:[number,number]|null;
  x:number|null;chanceFlag:'at-or-below'|'interval-reaches'|null;status:string;reason:string|null;reasonOriginal:string|null;exposure:string;exposureText:string;exposureSource:string|null;
  footnote:string;footnoteOriginal:string|null;notes:string;notesOriginal:string|null;version:string|null;licence:string;licenceOriginal:string|null;researchUse:boolean;
  idle:{detected:number;commandTrials:number;falseActivations:number;idleTrials:number;abstain:number}|null};
/* EEGPT (2026-10-13): one row per protocol in the same fields, from its own release (`eegpt`), after the group. */
/* The rows of core-matrix-update-20261106 (2026-11-06), shaped as released rows: the page embeds them per protocol
   (`core`), their details already in the page's language, their mode, note and terms in English as the released rows
   have them. They join the released rows in one table (the filter and the sort apply to all of them); scoring time is
   not recorded for them (a dash), and their dialog names recipe, role, backend and release, never the track's
   limitation, which describes the released rows. */
type CoreRow={id:string;name:string;family:string;mode:string;channels:number;subjects:number;y:number;x:number;interval:number[]|null;
  yDetail:string;xDetail:string;seconds:null;abstain:null;note:string;modelRights:string;release:string;recipe:string;role:string|null;backend:string;rowsHref:string};
type AnyRow=Row|CoreRow;
type FmData={release:string;eegpt?:{release:string;file:string};tracks:Record<string,{file:string;protocolHref:string;rows:FmRow[];eegpt?:FmRow;core?:CoreRow[];coreExposure?:{text:string;urls:string[]}}>};
const fmData:FmData=(()=>{try{return JSON.parse(document.querySelector('#fm-rows')?.textContent||'');}catch{return {release:'',tracks:{}};}})();
const fmOf=(id:string)=>fmData.tracks[id]??{file:'',protocolHref:'',rows:[]};
/* Two tracks carry a JSON fragment in their release text ('… v3 · {"mirror": …,
   "upstream": …}'). Printed as its fields, "mirror … · upstream …", as the
   protocol pages print it (versionText in src/data/protocols.ts). */
const versionText=(v:string)=>v.replace(/\{[^{}]*\}/g,f=>{try{return Object.entries(JSON.parse(f) as Record<string,unknown>).map(([k,x])=>k+' '+String(x)).join(' · ');}catch{return f;}});
const xValue=(r:AnyRow)=>track.type==='tradeoff'?pct(r.x):r.x.toFixed(3);
const isCore=(r:AnyRow):r is CoreRow=>'release' in r&&typeof (r as CoreRow).release==='string';
const mergedRows=():AnyRow[]=>[...track.rows,...(fmOf(track.id).core??[])];

/** Seed-sensitivity record, present on the two tracks that were re-run. */
type SeedSensitivity={model:string;seeds:number[];balancedAccuracyPercent:number[];meanPercent:number;sampleSdPercentagePoints:number};
const seedInfo=(t:Track)=>(t as Partial<{seedSensitivity:SeedSensitivity}>).seedSensitivity;

/** Where the displayed (original-seed) value sits among the seeds actually run. */
function seedRank(ss:SeedSensitivity){
  const v=ss.balancedAccuracyPercent,shown=v[0],hi=Math.max(...v),lo=Math.min(...v);
  const key=shown>=hi?'highest':shown<=lo?'lowest':'middle';
  return {shown,hi,lo,word:S.seedWord[key]};
}

/* The headline number on these rows is one seed. Saying so only inside the
   protocol dialog left the table looking like a settled measurement, so the
   condition travels with the number instead. */
function seedFlag(r:AnyRow){
  const ss=seedInfo(track);
  if(!ss||ss.model!==r.name)return '';
  const {hi,lo,word}=seedRank(ss);
  return '<span class="flag seed">'+S.seed(word,ss.balancedAccuracyPercent.length,lo.toFixed(2),hi.toFixed(2),ss.meanPercent.toFixed(2))+'</span>';
}

/* A zero false-activation rate produced by participants who always abstain is
   not reliability. The count was only in the model dialog; it belongs next to
   the 0.0% a reader is scanning. */
function abstainFlag(r:AnyRow){
  if(track.type!=='tradeoff'||!r.abstain)return '';
  return '<span class="flag">'+S.abstained(r.abstain,r.subjects)+'</span>';
}

/* `scope` already carries the clearest statement of why the retained seed is the
   retained one. It was sitting unused in the data while the weaker sentence was
   the only thing shown, which is the reverse of what a sceptical reader needs —
   on both seed-tested tracks the retained value is also the highest of the three. */
function seedScopeNote(){
  const ss=seedInfo(track) as (SeedSensitivity&{scope?:string})|undefined;
  if(!ss)return '';
  const {word}=seedRank(ss);
  return '<p class="detail-note"><span'+EN+'>'+esc(ss.scope??'')+'</span>'+S.scopeTail(word)+'</p>';
}

/* The released privacy review reads as the reviewer's working notes, so the
   dialog treats it as the protocol pages (/protocols/<id>/) do: one site-written
   sentence, any consent caveat, the public-data register's reviewed rights note
   for the dataset, and a link to the protocol JSON, which holds the full note.
   The strings are the pages' own (protocolCopy in src/data/entity-copy.ts);
   check-workbench.mjs compares the two. The register note prints in English on
   both pages, marked lang="en" on the Chinese one: its Chinese is in
   src/data/directory-zh.json, which this script does not read. */
function privacyNote(){
  const note=data.datasets.find(d=>d.name===track.dataset)?.detail;
  const caveat=S.consentCaveat[track.id];
  return '<p class="protocol-privacy"><strong>'+S.privacy+'</strong> '+S.privacyNote+(caveat?' <span class="consent-caveat">'+caveat+'</span>':'')+' <a href="/data/'+track.id+'-protocol.json" download>'+S.privacyLink+'</a></p>'+
    (note?'<p class="protocol-register"><strong>'+S.register+'</strong> <span'+EN+'>'+esc(note)+'</span></p>':'');
}

const chanceOf=(t:Track)=>(t as Partial<{chanceLevel:number|null}>).chanceLevel ?? null;

/* Several rows sit at or below chance once their interval is taken into
   account. Chance was only ever stated inside the protocol, so a 49.4% on a
   50%-chance task read like an ordinary score. */
function chanceFlag(r:AnyRow){
  const c=chanceOf(track);
  if(c===null||track.type==='tradeoff')return '';
  const iv=(r as Partial<{interval:number[]|null}>).interval;
  if(r.y<=c)return '<span class="flag">'+S.atOrBelow(c)+'</span>';
  if(iv&&iv[0]<=c)return '<span class="flag">'+S.reaches(c)+'</span>';
  return '';
}
/* All eight protocols are listed as tabs rather than hidden in a <select>, so
   the shape of the release is visible before anything is chosen. Roving
   tabindex keeps the group a single stop in the tab order. */
const tabs=[...document.querySelectorAll<HTMLElement>('.track-tab')];
/** The protocol title as the page rendered it, so the locale's title has one source. */
const titleOf=(t:Track)=>tabs.find(b=>b.dataset.track===t.id)?.querySelector('strong')?.textContent||t.title;
function syncTabs(){
  $('#track-tabs').setAttribute('data-active',track.id);
  $('#track-panel').setAttribute('aria-labelledby','tab-'+track.id);
  for(const b of tabs){const on=b.dataset.track===track.id;b.setAttribute('aria-selected',on?'true':'false');b.tabIndex=on?0:-1;}
}

const dialog=$<HTMLDialogElement>('#detail-dialog');
function show(title:string,body:string){$('#dialog-title').textContent=title;$('#dialog-body').innerHTML=body;dialog.showModal();}
function visibleRows(){const f=$<HTMLSelectElement>('#family-filter').value,s=$<HTMLSelectElement>('#sort-results').value;return mergedRows().filter(r=>f==='all'||r.family===f).slice().sort((a,b)=>s==='y-desc'?b.y-a.y:s==='x-asc'?(track.type==='tradeoff'?a.x-b.x:b.x-a.x):a.name.localeCompare(b.name));}
/* The v9 rows of this protocol, in their own group: the family filter applies
   (they are foundation models), and a sort orders them within the group only,
   never in among the released rows. A cell not run has no number and sorts last. */
function visibleFm(panel='matrix'){const f=$<HTMLSelectElement>('#family-filter').value,s=$<HTMLSelectElement>('#sort-results').value;
  if(f!=='all'&&f!=='foundation')return [];
  const last=(v:number|null)=>v===null?1:0;
  return fmOf(track.id).rows.filter(r=>r.panel===panel).slice().sort((a,b)=>s==='y-desc'?last(a.y)-last(b.y)||(b.y??0)-(a.y??0)
    :s==='x-asc'?last(a.x)-last(b.x)||(track.type==='tradeoff'?(a.x??0)-(b.x??0):(b.x??0)-(a.x??0)):a.name.localeCompare(b.name));}
/* The flag the protocol page prints, computed there from the CSV's full values (the
   embedded figures are rounded to what the table shows): the same wording as the core rows. */
function fmChance(r:FmRow){
  const c=chanceOf(track);
  if(c===null||track.type==='tradeoff'||!r.chanceFlag)return '';
  return '<span class="flag">'+(r.chanceFlag==='at-or-below'?S.atOrBelow(c):S.reaches(c))+'</span>';
}
const fmBadge=(r:FmRow)=>r.exposure==='exposed'?'<span class="flag fm-badge" data-exposure="exposed">'+S.fmExposed+'</span>'
  :r.exposure==='unknown'?'<span class="flag fm-badge" data-exposure="unknown">'+S.fmUnknown+'</span>':'';
function fmRowHtml(r:FmRow,reference=false,eegpt=false){
  const tradeoff=track.type==='tradeoff',i=r.idle;
  const name='<td><button class="model-name" data-model="'+(eegpt?'eegpt:':'fm:')+esc(r.id)+'">'+esc(r.name)+' ↗</button><small'+EN+'>'+esc(r.mode)+' · '+r.channels+' ch</small>'+
    (reference?'<small>'+S.fmAblationReference+'</small>':'')+(r.researchUse?'<small class="fm-research-use">'+S.fmResearchUse+'</small>':'')+'</td>';
  const cells=r.status!=='complete'||r.y===null||r.x===null
    ?'<td colspan="2" class="fm-not-run"><strong>'+S.fmNotRun+'</strong><small>'+esc(r.reason??'')+'</small>'+fmBadge(r)+'</td>'
    :tradeoff&&i
      ?'<td><strong>'+pct(r.y)+'</strong><small>'+S.fmDetected(i.detected,i.commandTrials)+'</small>'+(i.abstain?'<span class="flag">'+S.abstained(i.abstain,r.subjects??0)+'</span>':'')+fmBadge(r)+'</td>'+
       '<td><strong>'+pct(r.x)+'</strong><small>'+S.fmIdle(i.falseActivations,i.idleTrials)+'</small></td>'
      :'<td><strong>'+pct(r.y)+'</strong><small>'+(r.interval?S.fmInterval(r.interval[0].toFixed(1),r.interval[1].toFixed(1)):'')+'</small>'+fmChance(r)+fmBadge(r)+'</td>'+
       '<td><strong>'+r.x.toFixed(3)+'</strong><small>'+S.fmF1+'</small></td>';
  return '<tr class="'+(eegpt?'fm-row eegpt-row':'fm-row')+'" data-fm="'+esc(r.id)+'">'+name+cells+'<td><small>'+S.fmNotPublished+'</small></td></tr>';
}
/* EEGPT's row, from its own release, after the further encoders' group: the family filter applies, as to them. */
function visibleEegpt(){const f=$<HTMLSelectElement>('#family-filter').value,r=fmOf(track.id).eegpt;return r&&(f==='all'||f==='foundation')?[r]:[];}
function eegptGroupHtml(e:FmRow[]){
  if(!e.length)return '';
  // On idle only the LaBraM row shares EEGPT's run (the CBraMod idle row is from another run, as its footnote says).
  return '<tr class="fm-group eegpt-group"><th colspan="4" scope="colgroup"><span class="fm-group-label">'+esc(track.type==='tradeoff'?S.eegptGroupIdle:S.eegptGroup)+' <a href="'+esc(fmOf(track.id).protocolHref)+'#eegpt">'+S.eegptGroupLink+'</a></span></th></tr>'+e.map(r=>fmRowHtml(r,false,true)).join('');
}
function fmGroupHtml(fm:FmRow[]){
  if(!fm.length)return '';
  const t=fmOf(track.id);
  return '<tr class="fm-group"><th colspan="4" scope="colgroup"><span class="fm-group-label">'+esc(S.fmGroup(fm.length,fm.filter(r=>r.status!=='complete').length))+' <a href="'+esc(t.protocolHref)+'#foundation-v9">'+S.fmGroupLink+'</a></span></th></tr>'+fm.map(r=>fmRowHtml(r)).join('');
}
function ablationHtml(){
  const ref=visibleFm().filter(r=>r.id.startsWith('eeg-fm-masking/')),sib=visibleFm('masking ablation');
  return ref.map(r=>fmRowHtml(r,true)).join('')+sib.map(r=>fmRowHtml(r)).join('');
}
function render(){
const rows=visibleRows();
$('#track-title').textContent=track.subtitle;
$('#track-meta').innerHTML=esc(track.dataset)+' · '+track.subjects+S.subjects+' · <span'+EN+'>'+esc(track.observations)+' · '+esc(track.exposure)+'</span>';
$('#track-limitation').textContent=track.limitation;
$('#track-rights').innerHTML='<span'+EN+'>'+esc(track.license)+'</span> · '+S.rights;
$<HTMLAnchorElement>('#track-source').href=track.source;
syncTabs();
$('#secondary-sort').textContent=track.type==='tradeoff'?S.secondaryUp:S.secondaryDown;
$('#metric-y-heading').textContent=metric(track.yLabel);$('#metric-x-heading').textContent=metric(track.xLabel);
$<HTMLAnchorElement>('#download-results').href='/data/'+track.id+'-results.csv';
const fm=visibleFm(),eg=visibleEegpt();
$('#result-rows').innerHTML=rows.length||fm.length||eg.length?rows.map(r=>{const own=isCore(r)?'':EN;return '<tr><td><button class="model-name" data-model="'+esc(r.id)+'">'+esc(r.name)+' ↗</button><small'+EN+'>'+esc(r.mode)+' · '+r.channels+' ch</small></td><td><strong>'+pct(r.y)+'</strong><small'+own+'>'+esc(r.yDetail)+'</small>'+chanceFlag(r)+seedFlag(r)+'</td><td><strong>'+xValue(r)+'</strong><small'+own+'>'+esc(r.xDetail)+'</small>'+abstainFlag(r)+'</td><td>'+(r.seconds==null?'—':r.seconds.toFixed(1)+'s')+'</td></tr>';}).join('')+fmGroupHtml(fm)+eegptGroupHtml(eg):'<tr><td colspan="4" class="empty">'+S.empty+'</td></tr>';
$('#ablation-rows').innerHTML=ablationHtml();
$<HTMLAnchorElement>('#download-fm').href='/data/'+fmOf(track.id).file;
$<HTMLAnchorElement>('#fm-terms-link').href=fmOf(track.id).protocolHref+'#v9-licences';
draw([...rows.map(r=>({name:r.name,family:r.family,y:r.y,x:r.x,interval:(r as Partial<{interval:number[]|null}>).interval??null,group:'core' as const})),
      ...fm.filter(r=>r.y!==null&&r.x!==null).map(r=>({name:r.name,family:'foundation',y:r.y as number,x:r.x as number,interval:r.interval,group:'fm' as const})),
      ...eg.filter(r=>r.y!==null&&r.x!==null).map(r=>({name:r.name,family:'foundation',y:r.y as number,x:r.x as number,interval:r.interval,group:'eegpt' as const}))],rows.length);
hint();
}
/* Only advertise horizontal scrolling when there is something to reach. */
function hint(){
const box=$('.table-panel .scroll'),el=$('#scroll-hint');
if(box.scrollWidth>box.clientWidth+1)el.setAttribute('data-overflow','');else el.removeAttribute('data-overflow');
}
window.addEventListener('resize',hint);
/* `rows` are the marks in table order: the core matrix rows, then the frozen
   foundation-encoder rows; `split` is where the frozen encoder group starts.
   Accuracy protocols render a horizontal dot-and-interval plot; the idle
   tradeoff protocol renders a 2D scatter with collision-avoided direct labels. */
type Mark={name:string;family:string;y:number;x:number;interval:number[]|null;group?:'core'|'fm'|'eegpt'};
function draw(rows:Mark[],split=rows.length){
const tradeoff=track.type==='tradeoff';
$('#chart-title').textContent=tradeoff?S.tradeoffTitle:S.accuracyTitle;
const chanceNote=chanceOf(track);
$('#chart-note').textContent=tradeoff?S.tradeoffNote:S.accuracyNote+(chanceNote!==null?S.chanceLine(chanceNote):S.chanceSee);
// Semantic 3-family key using generated.css swatches (s0 foundation, s1 compact, s4 classical)
// plus a dashed chance-line key when applicable. No inline styles (strict CSP).
const legendItems=[
  '<li><i class="s0"></i><span class="n">1</span> '+esc(S.famFoundation)+'</li>',
  '<li><i class="s1"></i><span class="n">2</span> '+esc(S.famSmall)+'</li>',
  '<li><i class="s4"></i><span class="n">3</span> '+esc(S.famClassical)+'</li>',
];
if(!tradeoff&&chanceNote!==null){
  legendItems.push('<li class="legend-chance"><svg class="swatch-line" viewBox="0 0 16 8" width="16" height="8" aria-hidden="true"><line x1="0" y1="4" x2="16" y2="4" stroke="'+CHANCE_LINE+'" stroke-width="1.6" stroke-dasharray="4 2.5"/></svg> '+esc(S.chanceShort(chanceNote))+'</li>');
}
$('#chart-legend').innerHTML=legendItems.join('');
if(!rows.length){$('#result-chart').innerHTML='<p class="empty">'+S.noResults+'</p>';return;}
const aria=esc(S.chartLabel(metric(track.yLabel),metric(track.xLabel)));
if(tradeoff){
  const scW=440,scH=304,scX0=56,scYTop=34,scY0=248,scPlotW=356,scPlotH=scY0-scYTop;
  const maxX=Math.max(5,...rows.map(r=>r.x))*1.18;
  let svg='<svg class="wb-svg wb-scatter" viewBox="0 0 '+scW+' '+scH+'" role="img" aria-label="'+aria+'">';
  [0,25,50,75,100].forEach(v=>{const y=scY0-scPlotH*v/100;svg+='<line class="wb-grid" x1="'+scX0+'" x2="'+(scX0+scPlotW)+'" y1="'+y+'" y2="'+y+'" stroke="#e7dccd" stroke-width="1"/><text class="wb-tick" x="'+(scX0-8)+'" y="'+(y+4)+'" text-anchor="end">'+v+'</text>';});
  [0,maxX/2,maxX].forEach(v=>{const x=scX0+scPlotW*v/maxX;svg+='<line class="wb-grid" x1="'+x+'" x2="'+x+'" y1="'+scYTop+'" y2="'+scY0+'" stroke="#f0e7da" stroke-width="1"/><text class="wb-tick" x="'+x+'" y="'+(scY0+18)+'" text-anchor="middle">'+v.toFixed(1)+'%</text>';});
  svg+='<line class="wb-axis-line" x1="'+scX0+'" x2="'+(scX0+scPlotW)+'" y1="'+scY0+'" y2="'+scY0+'" stroke="#d4c5b0" stroke-width="1"/>';
  svg+='<line class="wb-axis-line" x1="'+scX0+'" x2="'+scX0+'" y1="'+scYTop+'" y2="'+scY0+'" stroke="#d4c5b0" stroke-width="1"/>';
  svg+='<text class="wb-axis-lbl" x="'+scX0+'" y="18">'+esc(S.axisDetect)+'</text><text class="wb-axis-lbl" x="'+(scX0+scPlotW/2)+'" y="'+(scH-12)+'" text-anchor="middle">'+esc(S.axisFa)+'</text>';
  const pts=rows.map(row=>({row,px:scX0+clamp(row.x,0,maxX)/maxX*scPlotW,py:scY0-clamp(row.y,0,100)/100*scPlotH}));
  const order=pts.map((_,i)=>i).sort((a,b)=>pts[a].py-pts[b].py||pts[a].px-pts[b].px);
  const candidates:[number,number,'start'|'end'][]=[[9,4,'start'],[-9,4,'end'],[9,-9,'start'],[9,16,'start'],[-9,-9,'end'],[-9,16,'end'],[12,-21,'start'],[12,28,'start'],[-12,-21,'end'],[-12,28,'end']];
  const boxes:{x1:number;y1:number;x2:number;y2:number}[]=[];
  const overlapArea=(a:{x1:number;y1:number;x2:number;y2:number},b:{x1:number;y1:number;x2:number;y2:number})=>Math.max(0,Math.min(a.x2,b.x2)-Math.max(a.x1,b.x1))*Math.max(0,Math.min(a.y2,b.y2)-Math.max(a.y1,b.y1));
  for(const idx of order){
    const {row,px,py}=pts[idx],short=trunc(row.name,14),estW=short.length*6.4+4,estH=13;
    let chosen=candidates[0],bestBox={x1:px+9,y1:py-9,x2:px+9+estW,y2:py+4},minPen=Infinity;
    for(const [dx,dy,anchor] of candidates){
      const lx=px+dx,ly=py+dy;
      const box=anchor==='start'?{x1:lx,y1:ly-estH+2,x2:lx+estW,y2:ly+2}:{x1:lx-estW,y1:ly-estH+2,x2:lx,y2:ly+2};
      let pen=0;
      if(box.x1<scX0+2)pen+=(scX0+2-box.x1)*30;
      if(box.x2>scW-6)pen+=(box.x2-(scW-6))*30;
      if(box.y1<scYTop-6)pen+=(scYTop-6-box.y1)*30;
      if(box.y2>scY0+2)pen+=(box.y2-(scY0+2))*30;
      for(const b of boxes)pen+=overlapArea(box,b)*12;
      for(const p of pts){if(p.px>=box.x1-5&&p.px<=box.x2+5&&p.py>=box.y1-5&&p.py<=box.y2+5)pen+=180;}
      pen+=Math.hypot(dx,dy)*0.15;
      if(pen<minPen){minPen=pen;chosen=[dx,dy,anchor];bestBox=box;}
    }
    boxes.push(bestBox);
    const lx=px+chosen[0],ly=py+chosen[1],anchor=chosen[2],col=colorOf(row.family);
    const callout=Math.hypot(chosen[0],chosen[1]-4)>14;
    svg+='<g class="wb-point">';
    if(callout)svg+='<line class="wb-callout" x1="'+px+'" y1="'+py+'" x2="'+(anchor==='start'?lx-2:lx+2)+'" y2="'+(ly-3)+'" stroke="#c4b5a2" stroke-width="0.9"/>';
    svg+='<circle class="wb-dot" cx="'+px+'" cy="'+py+'" r="5" fill="'+col+'" stroke="#fffdf9" stroke-width="1.5"><title>'+esc(S.tipTradeoff(row.name,pct(row.y),pct(row.x)))+'</title></circle>';
    svg+='<text class="wb-scatter-lbl" x="'+lx+'" y="'+ly+'" text-anchor="'+anchor+'" fill="#1f1812">'+esc(short)+'</text></g>';
  }
  $('#result-chart').innerHTML=svg+'</svg>';
  return;
}
const W=440,x0=152,plotW=226,x1=x0+plotW,xVal=434,topPad=24,bottomPad=42,rowH=24,splitGap=18;
const hasSplit=split>0&&split<rows.length;
const rowY=(i:number)=>topPad+i*rowH+rowH/2+(hasSplit&&i>=split?splitGap:0);
const splitY=hasSplit?topPad+split*rowH+splitGap/2:0;
const plotBottom=topPad+rows.length*rowH+(hasSplit?splitGap:0);
const accH=plotBottom+bottomPad;
const xOfPct=(v:number)=>x0+clamp(v,0,100)/100*plotW;
const chance=chanceOf(track);
let svg='<svg class="wb-svg wb-dotplot" viewBox="0 0 '+W+' '+accH+'" role="img" aria-label="'+aria+'">';
svg+='<text class="wb-axis-lbl" x="'+(x0+plotW/2)+'" y="'+(accH-8)+'" text-anchor="middle">'+esc(metric(track.yLabel)+' %')+'</text>';
[0,25,50,75,100].forEach(v=>{const gx=xOfPct(v);svg+='<line class="wb-grid" x1="'+gx+'" x2="'+gx+'" y1="'+topPad+'" y2="'+plotBottom+'" stroke="'+(v===0?'#d4c5b0':'#e7dccd')+'" stroke-width="1"/><text class="wb-tick" x="'+gx+'" y="'+(plotBottom+16)+'" text-anchor="middle">'+v+'%</text>';});
if(chance!==null){
  const cx=xOfPct(chance),cAnchor=chance<16?'start':chance>84?'end':'middle';
  svg+='<g class="wb-chance-group"><line class="wb-chance" x1="'+cx+'" x2="'+cx+'" y1="'+(topPad-3)+'" y2="'+(plotBottom+2)+'" stroke="'+CHANCE_LINE+'" stroke-width="1.4" stroke-dasharray="4 3"/><text class="wb-chance-lbl" x="'+cx+'" y="'+(topPad-7)+'" text-anchor="'+cAnchor+'" fill="'+CHANCE_LINE+'">'+esc(S.chanceShort(chance))+'</text></g>';
}
if(hasSplit){
  svg+='<g class="wb-split-group"><line class="wb-split" x1="4" x2="'+xVal+'" y1="'+splitY+'" y2="'+splitY+'" stroke="#d4c5b0" stroke-width="1" stroke-dasharray="2 3"/><text class="wb-split-lbl" x="'+(x0-8)+'" y="'+(splitY+4)+'" text-anchor="end" fill="#68594c">'+esc(S.frozenEncoders)+'</text></g>';
}
rows.forEach((r,i)=>{
  const cy=rowY(i),px=xOfPct(r.y),col=colorOf(r.family);
  const hasIv=Array.isArray(r.interval)&&r.interval.length>=2;
  const tip=hasIv?S.tipInterval(r.name,pct(r.y),pct(r.interval![0]),pct(r.interval![1])):S.tip(r.name,pct(r.y));
  svg+='<g class="wb-row" data-family="'+esc(r.family)+'"><line class="wb-lane" x1="'+x0+'" x2="'+x1+'" y1="'+cy+'" y2="'+cy+'" stroke="#f3ece2" stroke-width="1"/>';
  svg+='<text class="wb-name" x="'+(x0-8)+'" y="'+(cy+4)+'" text-anchor="end" fill="#1f1812">'+esc(trunc(r.name,18))+'<title>'+esc(r.name)+'</title></text>';
  if(hasIv){svg+='<line class="wb-ci" x1="'+xOfPct(r.interval![0])+'" x2="'+xOfPct(r.interval![1])+'" y1="'+cy+'" y2="'+cy+'" stroke="'+col+'" stroke-opacity="0.48" stroke-width="2.4" stroke-linecap="round"/>';}
  svg+='<circle class="wb-dot" cx="'+px+'" cy="'+cy+'" r="4.5" fill="'+col+'" stroke="#fffdf9" stroke-width="1.4"><title>'+esc(tip)+'</title></circle>';
  svg+='<text class="wb-val" x="'+xVal+'" y="'+(cy+4)+'" text-anchor="end" fill="#1f1812">'+pct(r.y)+'</text></g>';
});
$('#result-chart').innerHTML=svg+'</svg>';
}
// Helper: let Ctrl/Cmd/Shift/Alt or non-primary clicks follow progressive-enhancement links normally.
const isModified=(e:Event)=>{const m=e as MouseEvent;return !!(m.metaKey||m.ctrlKey||m.shiftKey||m.altKey||(typeof m.button==='number'&&m.button!==0));};
// The panel is named by its tab (aria-labelledby, set in syncTabs); an
// aria-label beside it was ignored by every reader and only drifted.
function selectTrack(id:string){const found=data.tracks.find(t=>t.id===id);if(!found)throw new Error('Unknown track');track=found;render();}
$('#track-tabs').addEventListener('click',e=>{
  if(isModified(e))return;
  const b=(e.target as HTMLElement)?.closest?.<HTMLElement>('.track-tab');
  if(b?.dataset?.track){e.preventDefault?.();selectTrack(b.dataset.track);}
});
$('#track-tabs').addEventListener('keydown',e=>{
  const key=(e as KeyboardEvent).key,at=tabs.findIndex(b=>b.dataset.track===track.id);
  const next=key==='ArrowRight'||key==='ArrowDown'?at+1:key==='ArrowLeft'||key==='ArrowUp'?at-1:key==='Home'?0:key==='End'?tabs.length-1:-1;
  if(next<0&&key!=='Home')return;
  e.preventDefault();
  const target=tabs[(next+tabs.length)%tabs.length];
  if(!target?.dataset.track)return;
  selectTrack(target.dataset.track);target.focus();
});
/* Coverage matrix interactions:
   1) Family filter chips (button[data-matrix-family]) toggle tbody tr[data-family] via .hidden.
   2) Column headings ([data-jump]) link to /protocols/<id>/ without JS and switch the panel below with JS.
   3) Hovering a protocol column toggles data-col="active" on cells in that column. */
const overviewEl=document.querySelector<HTMLElement>('#overview');
if(overviewEl){
  overviewEl.addEventListener('click',e=>{
    const chip=(e.target as HTMLElement)?.closest?.<HTMLElement>('button[data-matrix-family]');
    const fam=chip?.dataset?.matrixFamily;
    if(fam){
      e.preventDefault?.();
      const chips=typeof overviewEl.querySelectorAll==='function'?[...overviewEl.querySelectorAll<HTMLElement>('button[data-matrix-family]')]:[];
      for(const c of chips)c.setAttribute('aria-pressed',c.dataset.matrixFamily===fam?'true':'false');
      const bodyRows=typeof overviewEl.querySelectorAll==='function'?[...overviewEl.querySelectorAll<HTMLElement>('tbody tr[data-family]')]:[];
      let shown=0;
      for(const tr of bodyRows){
        const hide=fam!=='all'&&tr.dataset.family!==fam;
        tr.hidden=hide;
        if(!hide)shown++;
      }
      const statusEl=typeof overviewEl.querySelector==='function'?(overviewEl.querySelector<HTMLElement>('#matrix-filter-status,[data-matrix-status]')):null;
      if(statusEl)statusEl.textContent=S.matrixShown(shown,bodyRows.length);
      return;
    }
    const a=(e.target as HTMLElement)?.closest?.<HTMLElement>('[data-jump]');
    if(a?.dataset?.jump)selectTrack(a.dataset.jump);
  });
  const matrixTable=typeof overviewEl.querySelector==='function'?overviewEl.querySelector<HTMLTableElement>('table.matrix'):null;
  if(matrixTable&&typeof matrixTable.querySelectorAll==='function'){
    let activeCol=-1;
    const setActiveCol=(col:number)=>{
      if(col===activeCol)return;
      for(const cell of matrixTable.querySelectorAll<HTMLElement>('[data-col]'))cell.removeAttribute('data-col');
      activeCol=col;
      if(col<1)return;
      for(const row of matrixTable.querySelectorAll<HTMLTableRowElement>('tr')){
        const cell=row.cells?.[col] as HTMLElement|undefined;
        if(cell)cell.setAttribute('data-col','active');
      }
    };
    matrixTable.addEventListener('mouseover',e=>{
      const cell=(e.target as HTMLElement)?.closest?.<HTMLTableCellElement>('th,td');
      setActiveCol(cell&&cell.cellIndex>=1?cell.cellIndex:-1);
    });
    matrixTable.addEventListener('mouseleave',()=>setActiveCol(-1));
  }
}
$('#family-filter').addEventListener('change',render);$('#sort-results').addEventListener('change',render);
$('#open-protocol').addEventListener('click',()=>show(titleOf(track)+S.protocol,
'<p'+EN+'>'+esc(track.subtitle)+'</p><ol'+EN+'>'+track.protocol.map(s=>'<li>'+esc(s)+'</li>').join('')+'</ol>'+
'<div class="detail-metrics"><div><small>'+S.stageSum+'</small><strong>'+track.elapsed.toFixed(1)+S.seconds+'</strong><small><span'+EN+'>'+esc(track.backend)+'</span>'+S.accel+'</small></div><div><small>'+S.stability+'</small><p lang="en">'+esc(track.selection)+'</p>'+seedScopeNote()+'</div></div>'+
'<p>'+S.release+'<span'+EN+'>'+esc(versionText(track.version))+'</span></p><p>'+S.protocolId+'<code>'+esc(track.protocolId)+'</code></p><p>'+S.audit+'<code>'+esc(track.auditSha)+'</code></p>'+
'<h3 class="detail-note">'+S.scope+'</h3><p>'+S.licence+'<span'+EN+'>'+esc(track.license)+'</span></p><div lang="en"><p>'+esc(track.attribution)+'</p><p>'+esc(track.rightsScope)+'</p></div>'+privacyNote()+'<p lang="en">'+esc(track.pretrainingOverlap)+'</p>'+coreExposureNote()+
'<a class="button" href="/data/'+track.id+'-protocol.json" download>'+S.dlProtocol+'</a> <a class="button" href="'+esc(track.source)+'" target="_blank" rel="noreferrer">'+S.original+'</a> <a class="button" href="'+esc(track.licenseUrl)+'" target="_blank" rel="noreferrer">'+S.licenceLink+'</a>'));
/* A v9 row's dialog: its figures, the exposure statement with its source, the
   row footnote, the export's notes and the weights licence (ZUNA 1.1's model-card
   sentence included), and where the whole row is printed. */
function fmDialog(r:FmRow){
  const t=fmOf(track.id),i=r.idle,tradeoff=track.type==='tradeoff';
  const orig=(o:string|null)=>o?'<span class="note-original" lang="en">'+esc(o)+'</span>':'';
  const figures=r.status!=='complete'||r.y===null||r.x===null?'<p class="detail-note"><strong>'+S.fmNotRun+'</strong> '+esc(r.reason??'')+orig(r.reasonOriginal)+'</p>'
    :'<div class="detail-metrics"><div><small>'+esc(metric(track.yLabel))+'</small><strong>'+pct(r.y)+'</strong><small>'+(tradeoff&&i?S.fmDetected(i.detected,i.commandTrials):r.interval?S.fmInterval(r.interval[0].toFixed(1),r.interval[1].toFixed(1)):'')+'</small></div>'+
     '<div><small>'+esc(metric(track.xLabel))+'</small><strong>'+(tradeoff?pct(r.x):r.x.toFixed(3))+'</strong><small>'+(tradeoff&&i?S.fmIdle(i.falseActivations,i.idleTrials):S.fmF1)+'</small></div></div>'+fmChance(r);
  show(r.name+' · '+titleOf(track),
    '<p><span'+EN+'>'+esc(r.mode)+'</span> · '+r.channels+' ch'+(r.subjects?' · '+r.subjects+S.participants:'')+'</p>'+figures+
    '<p class="detail-note">'+S.fmExposureLabel+esc(r.exposureText)+(r.exposureSource?' <a href="'+esc(r.exposureSource)+'" target="_blank" rel="noreferrer">'+S.fmSource+'</a>':'')+'</p>'+
    '<p class="detail-note">'+S.fmFootnote+esc(r.footnote)+orig(r.footnoteOriginal)+'</p>'+
    (r.notes?'<p class="detail-note"'+(r.notesOriginal?'':' lang="en"')+'>'+esc(r.notes)+orig(r.notesOriginal)+'</p>':'')+
    '<p class="detail-note">'+S.fmLicence+esc(r.licence)+orig(r.licenceOriginal)+'</p>'+
    (r.version?'<p class="detail-note">'+S.fmVersion+'<span'+EN+'>'+esc(r.version)+'</span></p>':'')+
    (r.researchUse?'<p class="detail-note fm-research-use">'+S.fmResearchUse+'</p>':'')+
    '<p class="detail-note">'+S.fmFrozen+'</p>'+
    '<a class="button" href="'+esc(t.protocolHref)+'#foundation-v9">'+S.fmGroupLink+'</a> <a class="button" href="'+esc(r.href)+'">'+S.fmMethod+'</a> <a class="button" href="/data/'+esc(t.file)+'" download>'+S.fmCsv+'</a>');
}
/* EEGPT's dialog: its figures, the exposure statement with its source, its footnotes, the weights terms, and where its
   whole row is printed (the protocol page's EEGPT section, its method page, its release's JSON). */
function eegptDialog(r:FmRow){
  const t=fmOf(track.id),i=r.idle,tradeoff=track.type==='tradeoff';
  const orig=(o:string|null)=>o?'<span class="note-original" lang="en">'+esc(o)+'</span>':'';
  show(r.name+' · '+titleOf(track),
    '<p><span'+EN+'>'+esc(r.mode)+'</span> · '+r.channels+' ch'+(r.subjects?' · '+r.subjects+S.participants:'')+'</p>'+
    '<div class="detail-metrics"><div><small>'+esc(metric(track.yLabel))+'</small><strong>'+pct(r.y as number)+'</strong><small>'+(tradeoff&&i?S.fmDetected(i.detected,i.commandTrials):r.interval?S.fmInterval(r.interval[0].toFixed(1),r.interval[1].toFixed(1)):'')+'</small></div>'+
    '<div><small>'+esc(metric(track.xLabel))+'</small><strong>'+(tradeoff?pct(r.x as number):(r.x as number).toFixed(3))+'</strong><small>'+(tradeoff&&i?S.fmIdle(i.falseActivations,i.idleTrials):S.fmF1)+'</small></div></div>'+fmChance(r)+
    '<p class="detail-note">'+S.fmExposureLabel+esc(r.exposureText)+(r.exposureSource?' <a href="'+esc(r.exposureSource)+'" target="_blank" rel="noreferrer">'+S.fmSource+'</a>':'')+'</p>'+
    '<p class="detail-note">'+S.eegptFootnotes+esc(r.footnote)+orig(r.footnoteOriginal)+'</p>'+
    '<p class="detail-note">'+S.fmLicence+esc(r.licence)+orig(r.licenceOriginal)+'</p>'+
    (r.notes?'<p class="detail-note"'+(r.notesOriginal||LANG==='zh'?'':' lang="en"')+'>'+esc(r.notes)+orig(r.notesOriginal)+'</p>':'')+
    '<p class="detail-note">'+(tradeoff?S.eegptFrozenIdle:S.eegptFrozen)+'</p>'+
    '<a class="button" href="'+esc(t.protocolHref)+'#eegpt">'+S.eegptGroupLink+'</a> <a class="button" href="'+esc(r.href)+'">'+S.fmMethod+'</a> <a class="button" href="/data/'+esc(fmData.eegpt?.file??'')+'" download>'+S.eegptJson+'</a>');
}
/* LaBraM and CBraMod: the owner's sourced exposure statement (2026-10-04), beside
   the released sentence, which stays as released. */
function coreExposureNote(){
  const c=fmOf(track.id) as {coreExposure?:{text:string;urls:string[]}};
  if(!c.coreExposure)return '';
  return '<p class="detail-note fm-core-exposure">'+S.coreExposureLead+esc(c.coreExposure.text)+S.stop+c.coreExposure.urls.map(u=>'<a href="'+esc(u)+'" target="_blank" rel="noreferrer">'+S.fmSource+'</a>').join(' ')+' '+S.coreExposureTail+'</p>';
}
$('#result-rows').addEventListener('click',e=>{
if(isModified(e))return;
const button=(e.target as HTMLElement)?.closest?.<HTMLElement>('[data-model]');if(!button)return;
e.preventDefault?.();
const fmId=button.dataset.model?.startsWith('fm:')?button.dataset.model.slice(3):null;
if(fmId!==null){const f=fmOf(track.id).rows.find(x=>x.id===fmId);if(f)fmDialog(f);return;}
if(button.dataset.model?.startsWith('eegpt:')){const f=fmOf(track.id).eegpt;if(f)eegptDialog(f);return;}
const r=mergedRows().find(r=>r.id===button.dataset.model);
if(!r)return;
if(isCore(r)){show(r.name+' · '+titleOf(track),
'<p><span'+EN+'>'+esc(r.mode)+'</span> · '+r.channels+' ch · '+r.subjects+S.participants+'</p><div class="detail-metrics"><div><small>'+esc(metric(track.yLabel))+'</small><strong>'+pct(r.y)+'</strong><small>'+esc(r.yDetail)+'</small></div><div><small>'+esc(metric(track.xLabel))+'</small><strong>'+xValue(r)+'</strong><small>'+esc(r.xDetail)+'</small></div></div>'+
'<p>'+S.coreRecipe+esc(r.recipe)+(r.role?' · '+esc(r.role):'')+'</p><p>'+S.coreBackend+'<span lang="en">'+esc(r.backend)+'</span></p>'+(r.note?'<p lang="en">'+esc(r.note)+'</p>':'')+
'<p class="detail-note" lang="en">'+esc(r.modelRights)+'</p><p class="detail-note">'+S.coreNoTime+'</p><p class="detail-note">'+S.coreRelease+'<code>'+esc(r.release)+'</code> · <a href="'+esc(r.rowsHref)+'">'+S.coreRows+'</a></p><p class="detail-note">'+S.cohortOnly+'</p>');return;}
show(r.name+' · '+titleOf(track),
'<p><span'+EN+'>'+esc(r.mode)+'</span> · '+r.channels+' ch · '+r.subjects+S.participants+'</p><div class="detail-metrics"><div><small>'+esc(metric(track.yLabel))+'</small><strong>'+pct(r.y)+'</strong><small'+EN+'>'+esc(r.yDetail)+'</small></div><div><small>'+esc(metric(track.xLabel))+'</small><strong>'+xValue(r)+'</strong><small'+EN+'>'+esc(r.xDetail)+'</small></div></div><p lang="en">'+esc(r.note)+'</p>'+
(r.abstain!==null?'<p class="detail-note">'+S.abstainNote(r.subjects,r.abstain)+'</p>':'')+
'<p class="detail-note" lang="en">'+esc(r.modelRights)+'</p><p class="detail-note" lang="en">'+esc(track.limitation)+'</p><p class="detail-note">'+S.cohortOnly+'</p>');});
$('#ablation-rows').addEventListener('click',e=>{
if(isModified(e))return;
const button=(e.target as HTMLElement)?.closest?.<HTMLElement>('[data-model]');if(!button)return;
const id=button.dataset.model?.startsWith('fm:')?button.dataset.model.slice(3):null;
const f=id===null?undefined:fmOf(track.id).rows.find(x=>x.id===id);
if(f){e.preventDefault?.();fmDialog(f);}});
$('#close-dialog').addEventListener('click',()=>dialog.close());dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();}});
render();
const context=(document as Document & {modelContext?:{registerTool:(tool:object,options:object)=>unknown}}).modelContext;
if(context?.registerTool){const lifecycle=new AbortController();window.addEventListener('pagehide',()=>lifecycle.abort(),{once:true});try{void Promise.resolve(context.registerTool({name:'configure_eeg_comparison',title:'Configure EEG comparison',description:'Change the visible evaluation track and model family, and return the measured comparison. Does not train models or alter scores.',inputSchema:{type:'object',properties:{trackId:{type:'string',enum:data.tracks.map(t=>t.id)},family:{type:'string',enum:['all','foundation','small','classical']}},required:['trackId'],additionalProperties:false},annotations:{readOnlyHint:false,untrustedContentHint:false},execute(input:unknown){if(!input||typeof input!=='object')throw new Error('Expected an object');const value=input as Record<string,unknown>;if(Object.keys(value).some(k=>!['trackId','family'].includes(k))||typeof value.trackId!=='string'||!data.tracks.some(t=>t.id===value.trackId)||value.family!==undefined&&!['all','foundation','small','classical'].includes(String(value.family)))throw new Error('Invalid track or model family');$<HTMLSelectElement>('#family-filter').value=String(value.family??'all');selectTrack(value.trackId);return {trackId:track.id,status:track.status,models:[...visibleRows().filter(r=>!isCore(r)).map(r=>({name:r.name,primaryMetric:r.y,secondaryMetric:r.x})),
...visibleRows().filter(isCore).map(r=>({name:r.name,primaryMetric:r.y,secondaryMetric:r.x,status:'complete',release:r.release})),
...visibleFm().map(r=>({name:r.name,primaryMetric:r.y,secondaryMetric:r.x,status:r.status==='complete'?'complete':'not run',release:fmData.release,pretrainingExposure:r.exposureText})),
...visibleEegpt().map(r=>({name:r.name,primaryMetric:r.y,secondaryMetric:r.x,status:'complete',release:fmData.eegpt?.release??'',pretrainingExposure:r.exposureText}))],limitation:track.limitation};}}, {signal:lifecycle.signal})).catch(()=>{});}catch{/* Unsupported experimental API leaves the regular controls usable. */}}
