<script setup lang="ts">
import {ref, shallowRef, onBeforeUnmount, onMounted} from 'vue'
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
<section class="scope">
 <strong>虚拟示波器 / USB 采集　{{model}}　{{running ? '连续采集中' : ''}}</strong>
 <p v-if="!api">等待桌面连接，请使用 USB 版桌面程序。</p>
 <fieldset :disabled="!api || busy || running">
  <template v-if="!model">
   <button @click="run('scan')">扫描 USB</button>
   <select v-model="id"><option :value="-1">虚拟示波器</option><option v-for="(d,i) in devices" :key="i" :value="i">{{d}}</option></select>
   <button @click="run('connect')">{{id===-1?'启动虚拟示波器':'连接仪器'}}</button>
  </template>
  <template v-else>
   <template v-if="model==='模拟'">
    <select v-model="kind" @change="reset"><option v-for="s in ['正弦','方波','三角波','噪声','削顶','交越','丢失']" :key="s">{{s}}</option></select>
    <select v-model="scale" @change="reset"><option v-for="s in [0.2,0.5,1,2,5]" :key="s" :value="s/1000">{{s}} ms/div</option></select>
   </template>
   <label><input type="checkbox" v-model="dual" @change="reset"> CH2 输入参考</label>
   <button @click="run('read')">单帧</button><button @click="running=true;run('read')">连续采集</button>
   <button @click="run('close')">断开</button>
   <template v-if="model!=='模拟'">
    <select v-model="key" @change="value=key==='source'?'CHAN1':''"><option v-for="(label,k) in {RUN:'运行',STOP:'停止',SING:'单次触发',time:'时基 s/div',CH1:'CH1 V/div',CH2:'CH2 V/div',source:'边沿触发源',level:'触发电平 V'}" :key="k" :value="k">{{label}}</option></select>
    <select v-if="key==='source'" v-model="value"><option>CHAN1</option><option>CHAN2</option></select>
    <input v-else-if="!['RUN','STOP','SING'].includes(key)" v-model="value" type="number" step="any">
    <button @click="run('control')">写入仪器</button>
   </template>
  </template>
 </fieldset>
 <button v-if="running" @click="pause">暂停显示</button>
 <span role="status">{{msg}}</span>
 <template v-if="frame">
  <svg viewBox="0 0 1000 170" aria-label="电压波形">
   <polyline :points="points(frame.y,frame)" stroke="#58e6c6"/>
   <polyline v-if="frame.x.length" :points="points(frame.x,frame)" stroke="#ffbc63"/>
  </svg>
  <p>{{frame.t.length}} 点 · {{fps.toFixed(1)}} 帧/s · CH1 {{frame.vpp}} Vpp · {{frame.hz??'—'}} Hz · THD {{frame.thd??'—'}} %（最高 {{frame.orders}} 阶） · 增益 {{frame.gain??'—'}} dB</p>
  <button :disabled="busy" @click="freeze(frame)">冻结并分析</button>
  <button @click="save(csv(frame))">保存 CSV</button>
  <details><summary>异常检测 · 连续三帧确认 · 缺失指标不判定</summary>
   <label v-for="(s,i) in ['丢失 Vpp 下限','峰顶驻留 %','增益偏移 dB','THD %']" :key="s">{{s}} <input type="number" min="0" v-model.number="limits[i]" @change="hits=[0,0,0,0]"></label>
  </details>
  <button v-if="alerts" @click="saveEvent">{{alerts}} · 保存事件</button>
 </template>
</section>
</template>
<style scoped>
.scope{display:block;position:relative;z-index:2;background:var(--panel-bg,rgba(128,128,128,.12));border:1px solid #7896a655;border-radius:14px;padding:12px;margin-bottom:12px;font-size:13px}
summary,button{cursor:pointer;font-weight:600}
fieldset{border:none;padding:6px 0;display:flex;flex-wrap:wrap;align-items:center}
button,select,input{margin:4px;border:1px solid #829aaa77;border-radius:8px;padding:6px;background:transparent;color:inherit}
fieldset button:last-child{background:#a54024;color:white}button:hover{background:#6294af33}button:disabled{opacity:.5}input[type=number]{width:88px}
svg{display:block;width:100%;background:#10202c;border-radius:10px;margin:8px 0;fill:none;stroke-width:1.5}
</style>



