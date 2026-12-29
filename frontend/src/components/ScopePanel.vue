<script setup lang="ts">
import {computed, ref, shallowRef, onBeforeUnmount, onMounted} from 'vue'
import {useSessionStore} from '../stores/session'

type Frame = {t:number[],y:number[],x:number[],hz:number|null,vpp:number,gain:number|null,thd:number|null,orders:number,flat:number,index:number}
type Reply = Frame & {devices:string[],model:string,error:string,lost:boolean,actual:string}
type Bridge = {instrument:(action:string,args:object)=>Promise<Reply>}
const store=useSessionStore()
const api=shallowRef<Bridge>()
function ready(){api.value=(window as Window & {pywebview?:{api:Bridge}}).pywebview?.api}
onMounted(()=>{ready();window.addEventListener('pywebviewready',ready)})
const devices=ref<string[]>([]), id=ref(-1), model=ref(''), msg=ref('')
const busy=ref(false), running=ref(false), dual=ref(false), kind=ref('正弦'), scale=ref(.001)
const frame=shallowRef<Frame>(), key=ref('time'), value=ref('0.001')
const limits=ref([.01,18,3,5]), alerts=ref(''), fps=ref(0)
const open=ref(false)
const expanded=computed(()=>open.value||Boolean(model.value)||running.value)
let timer=0, disposed=false, previous=0, baseline:number|null=null
let recent:Frame[]=[], hits=[0,0,0,0], cooldown=0
const event=shallowRef<Frame[]>([])
let tail=0
function pause(){running.value=false;window.clearTimeout(timer);previous=0;fps.value=0}
function reset(){
  pause();frame.value=undefined;alerts.value='';recent=[];event.value=[]
  baseline=null;hits=[0,0,0,0];tail=0;cooldown=0
}
onBeforeUnmount(()=>{
  disposed=true;pause();window.removeEventListener('pywebviewready',ready)
  void api.value?.instrument('close',{})
})
function detect(f:Frame){
  const tests=[f.vpp<limits.value[0]!, f.flat>limits.value[1]!,
    f.gain!=null && baseline!=null && Math.abs(f.gain-baseline)>limits.value[2]!,
    f.thd!=null && f.thd>limits.value[3]!]
  if(baseline==null) baseline=f.gain
  hits=tests.map((v,i)=>v?(hits[i]??0)+1:0)
  const names=['信号丢失','疑似削顶','增益变化','THD 超限'].filter((_,i)=>hits[i]!>=3)
  if(tail>0){event.value=[...event.value,f];tail--}
  if(names.length && Date.now()>cooldown && !tail){
    alerts.value='#'+f.index+' '+names.join('、')+' · 阈值 '+limits.value.join(' / ')
    event.value=[...recent,f];tail=2;cooldown=Date.now()+5000
  }
  recent=[...recent,f].slice(-2)
}
async function run(action:string){
  if(!api.value || busy.value || disposed)return
  busy.value=true;msg.value=''
  try{
    const r=await api.value.instrument(action,{id:id.value,dual:dual.value,kind:kind.value,scale:scale.value,key:key.value,value:value.value})
    if(disposed)return
    if(r.error){
      pause();msg.value=r.error
      if(r.lost){reset();model.value='';devices.value=[];id.value=-1}
      return
    }
    if(action==='scan'){devices.value=r.devices;id.value=-1;if(!r.devices.length)msg.value='未发现 RIGOL USB，请检查驱动和连接'}
    if(action==='connect'){reset();model.value=r.model}
    if(action==='close'){reset();model.value='';devices.value=[];id.value=-1}
    if(action==='control'){reset();msg.value='仪器回读 '+r.actual}
    if(action==='read'){
      frame.value=r;detect(r)
      const now=performance.now()
      if(previous)fps.value=1000/(now-previous)
      previous=running.value?now:0
      if(running.value)timer=window.setTimeout(()=>run('read'),100)
    }
  }catch{reset();msg.value='桌面通信中断，请重新连接';model.value=''}
  finally{busy.value=false}
}
function points(a:number[],f:Frame){
  const span=Math.max(.001,...f.y.map(Math.abs),...f.x.map(Math.abs))
  return a.map((v,i)=>[i*1000/(a.length-1),85-78*v/span].join(',')).join(' ')
}
function csv(f:Frame){
  const header='Time(s),CH1(V)'+(f.x.length?',CH2(V)':'')
  const data=f.t.map((t,i)=>[t,f.y[i],...(f.x.length?[f.x[i]]:[])].join(','))
  return new File([[header,...data].join('\n')],(model.value==='模拟'?'SIM-'+kind.value:'RIGOL')+'-'+Date.now()+'-'+f.index+'.csv',{type:'text/csv'})
}
async function freeze(f:Frame){
  pause();busy.value=true
  try{await store.handleUpload(csv(f));if(!store.uploadError)await store.applyMapping()}
  finally{busy.value=false}
}
function save(file:File){
  const a=document.createElement('a');a.href=URL.createObjectURL(file);a.download=file.name;a.click()
  window.setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
function saveEvent(){
  save(new File([JSON.stringify({model:model.value,kind:kind.value,reason:alerts.value,frames:event.value})],'scope-event.json'))
}
</script>
<template>
<section class="scope panel-card">
 <div class="scope-head">
  <div class="scope-title">
   <strong>示波器直连</strong>
   <span class="scope-sub">
    <template v-if="model">
     <i class="status-dot" :class="{ live: running }" aria-hidden="true" />{{ model }} · {{ running ? '连续采集中' : '已连接' }}
    </template>
    <template v-else>虚拟信号或 USB 采集</template>
   </span>
  </div>
  <button v-if="!model && !running" type="button" class="btn-secondary scope-toggle" @click="open = !open">
   {{ open ? '收起' : '展开采集' }}
  </button>
 </div>

 <div v-if="expanded" class="scope-body">
  <p v-if="!api" class="scope-note">等待桌面连接，请使用 USB 版桌面程序。</p>
  <fieldset :disabled="!api || busy || running">
   <template v-if="!model">
    <button type="button" class="btn-secondary" @click="run('scan')">扫描 USB</button>
    <select v-model="id"><option :value="-1">虚拟示波器</option><option v-for="(d,i) in devices" :key="i" :value="i">{{d}}</option></select>
    <button type="button" class="btn-primary" @click="run('connect')">{{id===-1?'启动虚拟示波器':'连接仪器'}}</button>
   </template>
   <template v-else>
    <template v-if="model==='模拟'">
     <select v-model="kind" @change="reset"><option v-for="s in ['正弦','方波','三角波','噪声','削顶','交越','丢失']" :key="s">{{s}}</option></select>
     <select v-model="scale" @change="reset"><option v-for="s in [0.2,0.5,1,2,5]" :key="s" :value="s/1000">{{s}} ms/div</option></select>
    </template>
    <label class="chk"><input type="checkbox" v-model="dual" @change="reset"> CH2 输入参考</label>
    <button type="button" class="btn-secondary" @click="run('read')">单帧</button><button type="button" class="btn-secondary" @click="running=true;run('read')">连续采集</button>
    <button type="button" class="btn-secondary" @click="run('close')">断开</button>
    <template v-if="model!=='模拟'">
     <select v-model="key" @change="value=key==='source'?'CHAN1':''"><option v-for="(label,k) in {RUN:'运行',STOP:'停止',SING:'单次触发',time:'时基 s/div',CH1:'CH1 V/div',CH2:'CH2 V/div',source:'边沿触发源',level:'触发电平 V'}" :key="k" :value="k">{{label}}</option></select>
     <select v-if="key==='source'" v-model="value"><option>CHAN1</option><option>CHAN2</option></select>
     <input v-else-if="!['RUN','STOP','SING'].includes(key)" v-model="value" type="number" step="any">
     <button type="button" class="btn-secondary" @click="run('control')">写入仪器</button>
    </template>
   </template>
  </fieldset>
  <div class="scope-live">
   <button v-if="running" type="button" class="btn-secondary" @click="pause">暂停显示</button>
   <span class="scope-msg" role="status">{{msg}}</span>
  </div>
  <template v-if="frame">
   <svg viewBox="0 0 1000 170" aria-label="电压波形">
    <polyline :points="points(frame.y,frame)" class="wave-ch1"/>
    <polyline v-if="frame.x.length" :points="points(frame.x,frame)" class="wave-ch2"/>
   </svg>
   <p class="frame-meta">{{frame.t.length}} 点 · {{fps.toFixed(1)}} 帧/s · CH1 {{frame.vpp}} Vpp · {{frame.hz??'—'}} Hz · THD {{frame.thd??'—'}} %（最高 {{frame.orders}} 阶） · 增益 {{frame.gain??'—'}} dB</p>
   <div class="frame-actions">
    <button type="button" class="btn-primary" :disabled="busy" @click="freeze(frame)">冻结并分析</button>
    <button type="button" class="btn-secondary" @click="save(csv(frame))">保存 CSV</button>
   </div>
   <details class="limits-box">
    <summary>异常检测 · 连续三帧确认 · 缺失指标不判定</summary>
    <div class="limits-grid">
     <label v-for="(s,i) in ['丢失 Vpp 下限','峰顶驻留 %','增益偏移 dB','THD %']" :key="s">{{s}} <input type="number" min="0" v-model.number="limits[i]" @change="hits=[0,0,0,0]"></label>
    </div>
   </details>
   <button v-if="alerts" type="button" class="alert-pill" @click="saveEvent">{{alerts}} · 保存事件</button>
  </template>
 </div>
</section>
</template>
<style scoped>
.scope{margin-bottom:12px;padding:0.65rem 0.9rem;font-size:13px}
.scope-head{display:flex;align-items:center;justify-content:space-between;gap:10px}
.scope-title{display:flex;align-items:baseline;gap:10px;min-width:0}
.scope-title strong{font-size:0.92rem;font-weight:600}
.scope-sub{display:inline-flex;align-items:center;gap:6px;font-size:0.78rem;color:var(--as-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.status-dot{width:7px;height:7px;border-radius:50%;background:var(--as-muted);flex:none}
.status-dot.live{background:#2E9E5B}
.scope-toggle{padding:0.3rem 0.7rem;font-size:12px}
.scope-body{margin-top:0.6rem;display:flex;flex-direction:column;gap:0.55rem}
.scope-note{margin:0;font-size:0.78rem;color:var(--as-muted)}
fieldset{border:none;padding:0;margin:0;display:flex;flex-wrap:wrap;align-items:center;gap:6px}
fieldset:disabled{opacity:0.55}
fieldset button,fieldset select,fieldset input{margin:0;font-size:0.8rem;padding:0.34rem 0.6rem}
.chk{display:inline-flex;align-items:center;gap:5px;font-size:0.8rem;color:var(--as-text-sec);cursor:pointer}
.scope-live{display:flex;align-items:center;gap:10px}
.scope-msg{font-size:0.78rem;color:var(--as-warn-text)}
svg{display:block;width:100%;background:var(--as-scope-bg);border:1px solid var(--as-border);border-radius:var(--as-radius-sm);fill:none;stroke-width:1.5}
.wave-ch1{stroke:var(--as-ch1)}
.wave-ch2{stroke:var(--as-ch2)}
.frame-meta{margin:0;font:0.74rem var(--as-mono);color:var(--as-muted)}
.frame-actions{display:flex;gap:8px}
.frame-actions button{font-size:0.8rem;padding:0.36rem 0.75rem}
.limits-box{border:1px solid var(--as-border);border-radius:var(--as-radius-sm);padding:0.45rem 0.7rem}
.limits-box summary{cursor:pointer;font-size:0.78rem;color:var(--as-text-sec)}
.limits-grid{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:0.5rem}
.limits-grid label{display:inline-flex;align-items:center;gap:6px;font-size:0.76rem;color:var(--as-muted)}
.limits-grid input{width:80px;font-size:0.78rem;padding:0.25rem 0.45rem}
.alert-pill{align-self:flex-start;border:1px solid var(--as-danger-border);background:var(--as-danger-bg);color:var(--as-danger-text);border-radius:var(--as-radius-sm);padding:0.3rem 0.8rem;font-size:0.76rem;cursor:pointer;transition:background-color 0.15s ease}
.alert-pill:hover{background:var(--as-accent-faint)}
.frame-meta {
  font-family: var(--as-mono);
  font-variant-numeric: tabular-nums;
}
</style>
