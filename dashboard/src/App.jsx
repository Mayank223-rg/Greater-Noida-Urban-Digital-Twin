import TrafficMap from "./TrafficMap";

import React, { useEffect, useMemo, useState } from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, LineChart, Line, Legend } from 'recharts';
import { Activity, BrainCircuit, CarFront, Wind, MapPin, ChevronDown, Search, Bell, Settings2, ArrowUpRight, ArrowDownRight, Clock3, Database, Layers3, RadioTower, Gauge, CloudSun, CircleDot, Menu, ExternalLink, Info } from 'lucide-react';

const activity = [
  {area:'KP III',activity:2.93,roads:955},{area:'KP V',activity:5.10,roads:451},
  {area:'Pari Chowk',activity:2.34,roads:1484},{area:'Surajpur',activity:3.29,roads:1134}
];
const areas = [
  {name:'Knowledge Park III',roads:955,trafficRows:'22,920',activity:'2.93%',status:'Baseline data'},
  {name:'Knowledge Park V',roads:451,trafficRows:'10,824',activity:'5.10%',status:'Baseline data'},
  {name:'Pari Chowk',roads:1484,trafficRows:'35,616',activity:'2.34%',status:'Baseline data'},
  {name:'Surajpur',roads:1134,trafficRows:'27,216',activity:'3.29%',status:'Baseline data'}
];
const sources = [
  {name:'SUMO synthetic traffic',detail:'24-hour scenario · 4,024 road segments',count:'96,576 rows',tag:'SIMULATED',tone:'violet'},
  {name:'Open-Meteo historical weather',detail:'4 areas · 24 hourly observations · 04 Oct 2022',count:'96 records',tag:'HISTORICAL',tone:'blue'},
  {name:'CPCB / XKDR station data',detail:'5 stations · 11 Oct–08 Nov 2026',count:'30,442 rows',tag:'GROUND MONITOR',tone:'green'},
  {name:'CREA satellite PM2.5',detail:'Daily gridded estimates · 2 distinct grid cells',count:'11,932 rows',tag:'SATELLITE',tone:'amber'},
  {name:'OpenAQ + Anahad',detail:'Historical sensors and one nearby community sensor',count:'691 rows',tag:'SENSOR',tone:'cyan'}
];
function Metric({icon:Icon,label,value,unit,sub,accent='cyan',flag}) { return <div className="metric card"><div className="metric-top"><span className={`metric-icon ${accent}`}><Icon size={18}/></span>{flag&&<span className="micro-flag">{flag}</span>}</div><div className="metric-label">{label}</div><div className="metric-value">{value}<small>{unit}</small></div><div className="metric-sub">{sub}</div></div> }
function App(){
 const [range,setRange]=useState('24-hour scenario'); const [active,setActive]=useState('Overview'); const [query,setQuery]=useState(''); const [menu,setMenu]=useState(false);
 const [apiData,setApiData]=useState({summary:null,status:null,evaluation:null});
 const [apiState,setApiState]=useState('loading');
 const [apiError,setApiError]=useState('');
 const [pollutionData,setPollutionData]=useState({metrics:null,forecast:null,stations:null,predictions:null});
 const [pollutionState,setPollutionState]=useState('loading');
 const [pollutionError,setPollutionError]=useState('');
 const [comparisonHorizon,setComparisonHorizon]=useState('1_hour');
 const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';

 useEffect(()=>{
  let cancelled=false;
  async function loadProjectData(){
   try{
    setApiState('loading');
    const endpoints=['/api/dashboard/summary','/api/rl/status','/api/rl/evaluation'];
    const responses=await Promise.all(endpoints.map(path=>fetch(`${API_BASE}${path}`)));
    const failed=responses.find(response=>!response.ok);
    if(failed) throw new Error(`API request failed (${failed.status})`);
    const [summary,status,evaluation]=await Promise.all(responses.map(response=>response.json()));
    if(!cancelled){setApiData({summary,status,evaluation});setApiState('connected');setApiError('');}
   }catch(error){
    if(!cancelled){setApiState('error');setApiError(error.message || 'Unable to connect to backend API');}
   }
  }
  loadProjectData();
  const interval=setInterval(loadProjectData,30000);
  return ()=>{cancelled=true;clearInterval(interval);};
 },[API_BASE]);

 useEffect(()=>{
  let cancelled=false;
  async function loadPollutionData(){
   try{
    setPollutionState('loading');
    const paths=['/api/pollution/metrics','/api/pollution/forecast','/api/pollution/stations','/api/pollution/predictions?pollutant=PM2.5&limit=120'];
    const responses=await Promise.all(paths.map(path=>fetch(`${API_BASE}${path}`)));
    const failed=responses.find(response=>!response.ok);
    if(failed) throw new Error(`Pollution API request failed (${failed.status})`);
    const [metrics,forecast,stations,predictions]=await Promise.all(responses.map(response=>response.json()));
    if(!cancelled){
     setPollutionData({metrics,forecast,stations,predictions});
     setPollutionState('connected');
     setPollutionError('');
    }
   }catch(error){
    if(!cancelled){
     setPollutionState('error');
     setPollutionError(error.message || 'Unable to load pollution data');
    }
   }
  }
  loadPollutionData();
  const interval=setInterval(loadPollutionData,300000);
  return ()=>{cancelled=true;clearInterval(interval);};
 },[API_BASE]);

 const evaluation=apiData.evaluation;
 const summary=apiData.summary;
 const training=apiData.status;
 const aggregate=evaluation?.aggregate_percentage_reductions;
 const paired=evaluation?.paired_results || [];
 const forecastStation=pollutionData.forecast?.stations?.[0];
 const forecastChartData=[1,6,12,24].map(hours=>{
  const item=forecastStation?.forecasts_by_horizon?.[`${hours}_hour`];
  return {
   horizon:`+${hours}h`,
   pm25:item?.forecasts?.['PM2.5'] ?? null,
   pm10:item?.forecasts?.PM10 ?? null
  };
 });
 const pollutionStations = pollutionData.forecast?.stations || [];
 const stationNames = {site_1541:'Knowledge Park III',site_5121:'Knowledge Park V'};
 const areaComparisonData = pollutionStations.map(st => {
  const horizonForecast = st.forecasts_by_horizon?.[comparisonHorizon]?.forecasts || {};
  const observed = (pollutionData.stations?.stations || []).find(x => x.station_id === st.station_id)?.latest_readings || {};
  return {
   area: stationNames[st.station_id] || st.station_id,
   observedPM25: observed['PM2.5'] ?? null,
   predictedPM25: horizonForecast['PM2.5'] ?? null,
   observedPM10: observed.PM10 ?? null,
   predictedPM10: horizonForecast.PM10 ?? null
  };
 });
 const selectedHorizonLabel = `+${comparisonHorizon.replace('_hour','')} hour`;
 const filtered=useMemo(()=>areas.filter(a=>a.name.toLowerCase().includes(query.toLowerCase())),[query]);
 const nav=[['Overview',Gauge],['Traffic intelligence',CarFront],['Air quality',Wind],['Digital twin map',MapPin],['RL signal control',RadioTower],['Model performance',BrainCircuit]];
 const sectionPage = active === 'Traffic intelligence' ? <>
  <div className="section-row"><div><h2>Traffic intelligence</h2><p>Hourly traffic simulation dataset · Greater Noida study areas</p></div><span className="status-pill good">Saved project data</span></div>
  <section className="metrics-grid"><Metric icon={Database} label="Hourly traffic records" value="96,576" unit="rows" sub="4,024 road segments × 24 hours"/><Metric icon={CarFront} label="Active traffic records" value="19,236" unit="rows" sub="Simulated traffic present" accent="blue"/><Metric icon={Activity} label="Inactive records" value="77,340" unit="rows" sub="No simulated traffic" accent="amber"/><Metric icon={Clock3} label="Simulation horizon" value="24" unit="hours" sub="One-day SUMO scenario" accent="violet"/></section>
  <div className="card evaluation-card"><div className="card-head"><div><h3>Study area traffic activity</h3><p>Active-record share from the saved synthetic SUMO dataset</p></div></div><div className="area-list">{areas.map(a=><div className="area-row" key={a.name}><div className="area-detail"><b>{a.name}</b><small>{a.roads.toLocaleString()} road segments · {a.trafficRows} hourly rows</small><div className="progress"><i style={{width:`${parseFloat(a.activity)}%`}}/></div></div><div className="area-activity"><b>{a.activity}</b><small>active records</small></div></div>)}</div><div className="evaluation-caveat"><Info size={14}/><span>Traffic demand is synthetic and generated for SUMO simulation. These values are not live traffic measurements.</span></div></div>
 </> : active === 'Air quality' ? <>
  <div className="section-row"><div><h2>Air quality</h2><p>Hourly station observations and one-hour-ahead pollution forecasts</p></div><span className={`status-pill ${pollutionState==='connected'?'good':pollutionState==='error'?'warn':'pending'}`}>{pollutionState==='connected'?'Pollution API connected':pollutionState==='error'?'Pollution API unavailable':'Loading pollution data'}</span></div>
  <section className="metrics-grid">
   <Metric icon={Wind} label="Monitoring stations" value={pollutionData.stations?.count ?? '—'} unit="stations" sub="Selected Greater Noida station records" accent="amber"/>
   <Metric icon={Database} label="Forecast horizon" value={pollutionData.forecast?.forecast_horizon ?? '—'} unit="hour(s)" sub="Model-generated next-hour estimate" accent="blue"/>
   <Metric icon={Activity} label="PM2.5 forecast" value={pollutionData.forecast?.stations?.[0]?.forecasts?.['PM2.5']?.toFixed?.(1) ?? '—'} unit="µg/m³" sub={pollutionData.forecast?.stations?.[0]?.station_id === "site_1541" ? "Knowledge Park III" : pollutionData.forecast?.stations?.[0]?.station_id === "site_5121" ? "Knowledge Park V" : "Latest station forecast"} accent="violet"/>
   <Metric icon={Activity} label="PM10 forecast" value={pollutionData.forecast?.stations?.[0]?.forecasts?.PM10?.toFixed?.(1) ?? '—'} unit="µg/m³" sub={pollutionData.forecast?.stations?.[0]?.station_id === "site_1541" ? "Knowledge Park III" : pollutionData.forecast?.stations?.[0]?.station_id === "site_5121" ? "Knowledge Park V" : "Latest station forecast"} accent="cyan"/>
  </section>
  <div className="card evaluation-card">
   <div className="card-head"><div><h3>Station-wise latest observations</h3><p>Most recent available hourly values returned by the pollution API</p></div><span className="subtle-count">{pollutionData.stations?.count ?? 0} STATIONS</span></div>
   <div className="evaluation-table-wrap"><table className="evaluation-table"><thead><tr><th>Station</th><th>PM2.5</th><th>PM10</th><th>NO₂</th><th>SO₂</th><th>Observed at</th></tr></thead><tbody>
    {(pollutionData.stations?.stations || []).map(st=><tr key={st.station_id}><td>{st.station_id === "site_1541" ? "Knowledge Park III" : st.station_id === "site_5121" ? "Knowledge Park V" : st.station_id}</td><td>{st.latest_readings?.['PM2.5'] ?? '—'}</td><td>{st.latest_readings?.PM10 ?? '—'}</td><td>{st.latest_readings?.NO2 ?? '—'}</td><td>{st.latest_readings?.SO2 ?? '—'}</td><td>{st.period_start ? new Date(st.period_start).toLocaleString() : '—'}</td></tr>)}
    {!pollutionData.stations?.stations?.length && <tr><td colSpan="6">{pollutionState==='loading'?'Loading station observations…':'No station observations returned.'}</td></tr>}
   </tbody></table></div>
   <div className="evaluation-caveat"><Info size={14}/><span>Station coordinates are not verified yet, so this dashboard deliberately does not plot guessed map markers. Forecasts are model estimates, not official AQI readings.</span></div>
  </div>
  {pollutionState==='error' && <div className="evaluation-caveat"><Info size={14}/><span>{pollutionError}. Confirm that FastAPI is running and the pollution endpoints are available.</span></div>}
 </> : active === 'Digital twin map' ? <>
  <div className="section-row"><div><h2>Digital twin map</h2><p>Geographic scope of the Greater Noida simulation study</p></div><span className="status-pill pending">Map layer not yet integrated</span></div>
  <div className="card evaluation-card"><h3>Study area coverage</h3><p className="metric-sub">The current project covers four study areas and 4,024 road segments.</p><div className="area-list">{areas.map((a,i)=><div className="area-row" key={a.name}><div className="area-index">0{i+1}</div><div className="area-detail"><b>{a.name}</b><small>{a.roads.toLocaleString()} road segments in the traffic network</small></div></div>)}</div><div className="evaluation-caveat"><Info size={14}/><span>This section is now navigable, but an interactive geographic map has not yet been connected. We should use the project's actual SUMO network and study-area geometry rather than inventing map locations.</span></div></div>
 </> : active === 'RL signal control' ? <>
  <div className="section-row"><div><h2>RL signal control</h2><p>Trained PPO controller · selected junction simulation evaluation</p></div><span className={`status-pill ${training?.training_status==='completed'?'good':'pending'}`}>{training?.training_status==='completed'?'Training completed':'Status unavailable'}</span></div>
  <section className="metrics-grid"><Metric icon={BrainCircuit} label="Algorithm" value={training?.algorithm || 'PPO'} unit="" sub={training?.policy || 'MlpPolicy'} accent="violet"/><Metric icon={Activity} label="Agent decisions" value={training?.actual_timesteps?.toLocaleString() || '—'} unit="steps" sub="Completed training run"/><Metric icon={CarFront} label="Mean queue reduction" value={aggregate?.queue_reduction_percent?.mean?.toFixed(2) || '—'} unit="%" sub="Four paired seeds"/><Metric icon={Clock3} label="Mean waiting reduction" value={aggregate?.waiting_reduction_percent?.mean?.toFixed(2) || '—'} unit="%" sub="Four paired seeds" accent="blue"/></section>
  <div className="card evaluation-card"><div className="card-head"><div><h3>Paired multi-seed evaluation</h3><p>Fixed-time baseline compared with deterministic PPO</p></div><span className="subtle-count">{paired.length} SEEDS</span></div><div className="evaluation-table-wrap"><table className="evaluation-table"><thead><tr><th>Seed</th><th>Queue reduction</th><th>Waiting reduction</th><th>Fixed crossings</th><th>PPO crossings</th></tr></thead><tbody>{paired.map(r=><tr key={r.seed}><td>{r.seed}</td><td>{r.queue_reduction_percent.toFixed(2)}%</td><td>{r.waiting_reduction_percent.toFixed(2)}%</td><td>{r.fixed_crossings}</td><td>{r.ppo_crossings}</td></tr>)}</tbody></table></div><div className="evaluation-caveat"><Info size={14}/><span>{evaluation?.interpretation || 'Evaluation interpretation is unavailable.'} This is a simulation experiment at the selected junction, not deployed live signal control.</span></div></div>
 </> : <>
  <div className="section-row"><div><h2>Model performance</h2><p>Prediction-model and reinforcement-learning experiment status</p></div><span className="status-pill good">Project snapshot</span></div>
  <section className="metrics-grid">
   <Metric icon={Activity} label="PM2.5 Random Forest MAE" value="24.52" unit="µg/m³" sub="Chronological hold-out test" accent="amber"/>
   <Metric icon={Activity} label="PM2.5 persistence MAE" value="20.37" unit="µg/m³" sub="Simple last-value baseline" accent="blue"/>
   <Metric icon={Wind} label="PM10 Random Forest MAE" value="36.13" unit="µg/m³" sub="Chronological hold-out test" accent="violet"/>
   <Metric icon={Wind} label="PM10 persistence MAE" value="33.76" unit="µg/m³" sub="Simple last-value baseline" accent="cyan"/>
  </section>
  <div className="card evaluation-card"><div className="card-head"><div><h3>Pollution forecasting model evaluation</h3><p>Saved evaluation metrics from the current two-station, 29-day dataset</p></div><span className={`status-pill ${pollutionState==='connected'?'good':'pending'}`}>{pollutionState==='connected'?'Metrics API connected':'Using saved evaluation summary'}</span></div>
   <div className="evaluation-table-wrap"><table className="evaluation-table"><thead><tr><th>Target</th><th>Model</th><th>MAE (µg/m³)</th><th>RMSE (µg/m³)</th><th>R²</th></tr></thead><tbody>
    <tr><td>PM2.5</td><td>Random Forest</td><td>24.52</td><td>44.90</td><td>0.763</td></tr>
    <tr><td>PM2.5</td><td>Persistence baseline</td><td>20.37</td><td>37.76</td><td>0.832</td></tr>
    <tr><td>PM10</td><td>Random Forest</td><td>36.13</td><td>61.10</td><td>0.724</td></tr>
    <tr><td>PM10</td><td>Persistence baseline</td><td>33.76</td><td>53.78</td><td>0.786</td></tr>
   </tbody></table></div>
   <div className="divider"/><h3>Traffic speed prediction</h3><p className="metric-sub">Saved project snapshot reports Random Forest performance of 8.49 km/h MAE and R² of 0.680 on a chronological split.</p>
   <div className="divider"/><h3>PPO controller</h3><p className="metric-sub">Training status: {training?.training_status || 'not available'} · decisions: {training?.actual_timesteps?.toLocaleString() || '—'} · mean queue reduction: {aggregate?.queue_reduction_percent?.mean?.toFixed(2) || '—'}%.</p>
   <div className="evaluation-caveat"><Info size={14}/><span>The persistence baseline currently outperforms Random Forest for both pollutants. The available pollution dataset covers 29 days and two selected stations, so these results are preliminary and should not be presented as year-round validation. Metrics are shown from the completed training evaluation; the API is also queried for its saved metrics.</span></div>
  </div>
 </>;

 return <div className="app-shell">
  <aside className={`sidebar ${menu?'open':''}`}>
   <div className="brand"><div className="brand-mark"><Layers3 size={21}/></div><div><b>URBAN<span> TWIN</span></b><small>GREATER NOIDA · INDIA</small></div></div>
   <div className="workspace-label">WORKSPACE</div>
   <nav>{nav.map(([name,Icon])=><button key={name} className={`nav-item ${active===name?'selected':''}`} onClick={()=>{setActive(name);setMenu(false)}}><Icon size={17}/><span>{name}</span>{name==='Overview'&&<i/>}</button>)}</nav>
   <div className="sidebar-bottom"><div className="system-card"><div className="system-head"><span className="pulse"/> DATA PIPELINE</div><b>{apiState==='connected' ? 'Backend connected' : apiState==='loading' ? 'Connecting…' : 'API unavailable'}</b><p>Dashboard reads saved project outputs through FastAPI. Live city feeds are not connected.</p><span className="outline-pill">{apiState==='connected' ? 'PROJECT API ONLINE' : apiState==='error' ? 'CHECK BACKEND' : 'CONNECTING'}</span></div><div className="profile"><div className="avatar">GN</div><div><b>Research workspace</b><small>BTech CSE · AIML</small></div><Settings2 size={16}/></div></div>
  </aside>
  <main className="main">
   <header className="topbar"><button className="mobile-menu" onClick={()=>setMenu(!menu)}><Menu size={20}/></button><div className="crumb">Workspace <span>/</span> <b>{active}</b></div><div className="top-actions"><div className="data-state"><span className={`dot ${apiState==='error'?'offline':''}`}/> {apiState==='connected' ? 'API connected' : apiState==='loading' ? 'Connecting API' : 'API offline'}</div><button className="icon-button"><Bell size={17}/></button><button className="icon-button"><Settings2 size={17}/></button></div></header>
   <div className="content">
    <section className="page-heading"><div><div className="eyebrow"><span className="eyebrow-line"/> INTELLIGENT URBAN MONITORING</div><h1>Greater Noida <span>Digital Twin</span></h1><p className="intro">A unified view of simulated mobility, environmental observations and predictive model experiments.</p></div><div className="heading-right"><div className="date-chip"><Clock3 size={14}/> Project data snapshot</div><button className="export-btn" onClick={()=>window.print()}>Export view <ArrowUpRight size={15}/></button></div></section>
    <section className="notice"><Info size={17}/><div><b>Research dashboard · Not a live city-control system</b><p>Values come from saved simulations and datasets served by the project API. Live sensors and live traffic feeds are not connected; PPO evaluation is historical simulation output, not deployed signal control.</p>{apiState==='error'&&<p className="api-error">Backend connection error: {apiError}. Start FastAPI at {API_BASE}.</p>}</div><span className="notice-tag">{apiState==='connected'?'API DATA CONNECTED':'DATA PROVENANCE ON'}</span></section>
    {active === "Overview" ? <>
    <div className="section-row"><div><h2>System overview</h2><p>Core coverage and model status from the current project snapshot</p></div><div className="range-select"><span>Traffic dataset</span><select value={range} onChange={e=>setRange(e.target.value)}><option>24-hour scenario</option><option>Historical baseline</option><option>All project sources</option></select><ChevronDown size={14}/></div></div>
    <section className="metrics-grid">
     <Metric icon={CarFront} label="Traffic dataset" value="96,576" unit="rows" sub="4,024 roads · 24 hourly intervals" accent="cyan" flag="SUMO SIMULATED"/>
     <Metric icon={MapPin} label="Road network" value="4,024" unit="segments" sub="Across four Greater Noida study areas" accent="blue"/>
     <Metric icon={Wind} label="Pollution master" value="43,065" unit="records" sub="4 sources · mixed hourly and daily data" accent="amber" flag="MULTI-SOURCE"/>
     <Metric icon={BrainCircuit} label="Traffic speed model" value="8.49" unit="km/h MAE" sub="Chronological split · beats persistence" accent="violet" flag="EVALUATED"/>
    </section>
    <section className="rl-live-section">
     <div className="section-row"><div><h2>Adaptive signal control · PPO evaluation</h2><p>Results loaded from the completed paired multi-seed SUMO evaluation</p></div><span className={`status-pill ${apiState==='connected'?'good':'pending'}`}>{apiState==='connected'?'API connected':'Awaiting API'}</span></div>
     {apiState==='connected' && summary && evaluation ? <>
      <div className="metrics-grid rl-metrics">
       <Metric icon={CarFront} label="Mean queue reduction" value={aggregate?.queue_reduction_percent?.mean?.toFixed(2) ?? '—'} unit="%" sub={`Across ${evaluation.seeds?.length ?? 0} paired seeds`} accent="cyan" flag="PPO VS FIXED-TIME"/>
       <Metric icon={Clock3} label="Mean waiting reduction" value={aggregate?.waiting_reduction_percent?.mean?.toFixed(2) ?? '—'} unit="%" sub="Waiting-time integral reduction" accent="blue"/>
       <Metric icon={BrainCircuit} label="Training decisions" value={training?.actual_timesteps?.toLocaleString() ?? '—'} unit="steps" sub={`${training?.algorithm ?? 'PPO'} · ${training?.policy ?? 'MLP policy'}`} accent="violet"/>
       <Metric icon={Activity} label="Junction crossings" value={summary.evaluation.average_ppo_crossings?.toFixed(2) ?? '—'} unit="avg" sub={`Fixed-time average: ${summary.evaluation.average_fixed_crossings?.toFixed(2) ?? '—'}`} accent="amber"/>
      </div>
      <div className="card evaluation-card">
       <div className="card-head"><div><h3>Paired seed comparison</h3><p>All evaluation seeds are shown; no best-seed selection</p></div><span className="subtle-count">{evaluation.seeds?.length ?? 0} SEEDS</span></div>
       <div className="evaluation-table-wrap"><table className="evaluation-table"><thead><tr><th>Seed</th><th>Queue reduction</th><th>Waiting reduction</th><th>Fixed crossings</th><th>PPO crossings</th></tr></thead><tbody>{paired.map(row=><tr key={row.seed}><td>{row.seed}</td><td>{row.queue_reduction_percent.toFixed(2)}%</td><td>{row.waiting_reduction_percent.toFixed(2)}%</td><td>{row.fixed_crossings}</td><td>{row.ppo_crossings}</td></tr>)}</tbody></table></div>
       <div className="evaluation-caveat"><Info size={14}/><span>{evaluation.interpretation}</span></div>
      </div>
     </> : <div className="card api-placeholder">{apiState==='loading'?'Loading PPO evaluation from the backend…':`PPO metrics are unavailable: ${apiError}`}</div>}
    </section>
    <section className="grid-main">
     <div className="card chart-card"><div className="card-head"><div><h3>Simulated traffic activity by area</h3><p>Share of active road-time records in the 24-hour SUMO scenario</p></div><span className="legend-chip"><i/> SUMO-derived</span></div><div className="chart-legend"><span><i className="cyan-dot"/> Active record percentage</span><span><i className="blue-dot"/> Road segments per area</span></div><div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><BarChart data={activity} margin={{top:10,right:8,left:-20,bottom:0}}><CartesianGrid stroke="#202b3b" strokeDasharray="3 5" vertical={false}/><XAxis dataKey="area" tick={{fill:'#8290a5',fontSize:10}} axisLine={false} tickLine={false}/><YAxis tick={{fill:'#8290a5',fontSize:11}} axisLine={false} tickLine={false} unit="%"/><Tooltip contentStyle={{background:'#111b2a',border:'1px solid #29384d',borderRadius:10,color:'#e9f0f8'}} formatter={(v,n)=>[n==='activity'?`${v}%`:v,n==='activity'?'Active records':'Road segments']}/><Bar dataKey="activity" name="Active records" fill="#3dd9c5" radius={[5,5,0,0]} maxBarSize={42}/></BarChart></ResponsiveContainer></div><div className="chart-foot"><span><b>4,024</b> road segments</span><span><b>24 h</b> simulated period</span><span className="source-note">SUMO synthetic data · not observed live traffic</span></div></div>
     <div className="card model-card"><div className="card-head"><div><h3>Model readiness</h3><p>Current evaluation status</p></div><BrainCircuit size={19} className="muted-icon"/></div><div className="model-row"><div className="model-symbol cyan-bg"><CarFront size={18}/></div><div className="model-info"><b>Traffic speed prediction</b><small>Random Forest · 5-minute ahead</small></div><span className="status-pill good">Evaluated</span></div><div className="model-stats"><div><small>Chronological MAE</small><b>8.49</b><em>km/h</em></div><div><small>Chronological R²</small><b>0.680</b><em>score</em></div></div><div className="divider"/><div className="model-row"><div className="model-symbol amber-bg"><Wind size={18}/></div><div className="model-info"><b>PM2.5 forecasting</b><small>RF + lag-feature experiments</small></div><span className="status-pill warn">Needs work</span></div><div className="model-stats"><div><small>Best baseline MAE</small><b>19.52</b><em>µg/m³</em></div><div><small>Best baseline R²</small><b>0.794</b><em>score</em></div></div><div className="callout">Persistence baseline outperformed the tested RF and HistGradientBoosting models. Model improvement remains in progress.</div><div className="rl-status"><div className="rl-icon"><RadioTower size={17}/></div><div><b>RL signal control</b><small>{training?.training_status==='completed' ? `PPO trained · ${training.actual_timesteps?.toLocaleString()} decisions · evaluation ${evaluation?.status || 'available'}` : apiState==='connected' ? 'Training status unavailable' : 'Waiting for backend connection'}</small></div><span className={`status-pill ${training?.training_status==='completed'?'good':'pending'}`}>{training?.training_status==='completed'?'Trained':'Checking'}</span></div></div>
    </section>
    <section className="grid-bottom">
     <div className="card area-card"><div className="card-head"><div><h3>Study area coverage</h3><p>Traffic ML dataset distribution by road segment</p></div><span className="subtle-count">4 AREAS</span></div><div className="search-box"><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search study areas"/></div><div className="area-list">{filtered.map((a,i)=><div className="area-row" key={a.name}><div className="area-index">0{i+1}</div><div className="area-detail"><b>{a.name}</b><small>{a.roads.toLocaleString()} road segments · {a.trafficRows} hourly rows</small><div className="progress"><i style={{width:`${a.roads/1484*100}%`}}/></div></div><div className="area-activity"><b>{a.activity}</b><small>active records</small></div></div>)}</div><div className="area-foot">Activity percentages reflect the synthetic SUMO traffic dataset, not measured real-world traffic.</div></div>
     <div className="card provenance-card"><div className="card-head"><div><h3>Data source registry</h3><p>Inputs currently represented in the project</p></div><Database size={18} className="muted-icon"/></div><div className="source-list">{sources.map(s=><div className="source-row" key={s.name}><div className={`source-mark ${s.tone}`}><CircleDot size={15}/></div><div className="source-detail"><b>{s.name}</b><small>{s.detail}</small></div><div className="source-meta"><b>{s.count}</b><span className={`source-tag ${s.tone}`}>{s.tag}</span></div></div>)}</div><div className="provenance-note"><Info size={14}/> Pollution sources have different dates, spatial coverage and temporal resolutions. They are not one synchronized live feed.</div></div>
    </section>
    </> : <section className="module-page">
     {active === "Traffic intelligence" && <div className="card module-card"><div className="module-kicker">SUMO SIMULATED TRAFFIC</div><h2>Traffic intelligence</h2><p>Hourly traffic features from the Greater Noida SUMO simulation. These are simulated records, not live traffic observations.</p><div className="module-stat-grid"><div><small>Hourly records</small><b>96,576</b></div><div><small>Road segments</small><b>4,024</b></div><div><small>Time horizon</small><b>24 hours</b></div><div><small>Study areas</small><b>4</b></div></div><h3>Study-area distribution</h3><div className="module-table-wrap"><table className="evaluation-table"><thead><tr><th>Area</th><th>Roads</th><th>Hourly rows</th><th>Active records</th></tr></thead><tbody><tr><td>Knowledge Park III</td><td>955</td><td>22,920</td><td>2.93%</td></tr><tr><td>Knowledge Park V</td><td>451</td><td>10,824</td><td>5.10%</td></tr><tr><td>Pari Chowk</td><td>1,484</td><td>35,616</td><td>2.34%</td></tr><tr><td>Surajpur</td><td>1,134</td><td>27,216</td><td>3.29%</td></tr></tbody></table></div><div className="module-note">Activity is sparse in this synthetic scenario and is not a measure of real-world congestion.</div></div>}
     {active === "Air quality" && <div className="card module-card">
      <div className="module-kicker">LIVE API · HOURLY POLLUTION OBSERVATIONS</div>
      <h2>Air quality</h2>
      <p>Station-wise hourly observations and one-hour-ahead forecasts from the connected pollution API.</p>
      <div className="module-stat-grid">
       <div><small>Monitoring stations</small><b>{pollutionData.stations?.count ?? "—"}</b></div>
       <div><small>Forecast horizons</small><b>{(pollutionData.forecast?.available_horizons_hours || []).join(", ") || "—"} h</b></div>
       <div><small>PM2.5 forecast</small><b>{pollutionData.forecast?.stations?.[0]?.forecasts?.["PM2.5"]?.toFixed?.(1) ?? "—"} µg/m³</b></div>
       <div><small>PM10 forecast</small><b>{pollutionData.forecast?.stations?.[0]?.forecasts?.PM10?.toFixed?.(1) ?? "—"} µg/m³</b></div>
      </div>
      <h3>Future pollution forecast</h3>
      <p>Recursive Random Forest estimates for the selected station: {forecastStation?.station_id === "site_1541" ? "Knowledge Park III" : forecastStation?.station_id === "site_5121" ? "Knowledge Park V" : forecastStation?.station_id || "Awaiting station data"}.</p>
      <div className="module-stat-grid">
       {[1,6,12,24].map(hours=>{
        const item=forecastStation?.forecasts_by_horizon?.[`${hours}_hour`];
        return <div key={hours}><small>+{hours} hour PM2.5</small><b>{item?.forecasts?.["PM2.5"] != null ? `${Number(item.forecasts["PM2.5"]).toFixed(1)} µg/m³` : "—"}</b><small>PM10: {item?.forecasts?.PM10 != null ? `${Number(item.forecasts.PM10).toFixed(1)} µg/m³` : "—"}</small></div>;
       })}
      </div>
      <div style={{width:"100%",height:300,marginTop:16}}>
       <ResponsiveContainer width="100%" height="100%">
        <LineChart data={forecastChartData} margin={{top:10,right:20,left:5,bottom:5}}>
         <CartesianGrid strokeDasharray="3 3" stroke="#334155"/>
         <XAxis dataKey="horizon" stroke="#94a3b8"/>
         <YAxis stroke="#94a3b8" unit=" µg/m³"/>
         <Tooltip contentStyle={{background:"#111d2e",border:"1px solid #334155",borderRadius:8,color:"#fff"}}/>
         <Legend/>
         <Line type="monotone" dataKey="pm25" name="PM2.5" stroke="#f97316" strokeWidth={3} connectNulls dot={{r:4}}/>
         <Line type="monotone" dataKey="pm10" name="PM10" stroke="#a78bfa" strokeWidth={3} connectNulls dot={{r:4}}/>
        </LineChart>
       </ResponsiveContainer>
      </div>
      <div className="divider" style={{margin:'24px 0'}}/>
      <h3>Area-wise pollution comparison</h3>
      <p>Compare the latest available station observation with the model forecast for each monitored study area.</p>
      <div className="range-select" style={{display:'inline-flex',margin:'8px 0 16px'}}>
       <span>Forecast horizon</span>
       <select value={comparisonHorizon} onChange={e=>setComparisonHorizon(e.target.value)}>
        <option value="1_hour">+1 hour</option>
        <option value="6_hour">+6 hours</option>
        <option value="12_hour">+12 hours</option>
        <option value="24_hour">+24 hours</option>
       </select>
       <ChevronDown size={14}/>
      </div>
      <div className="module-stat-grid">
       {areaComparisonData.map(row=><div key={row.area}>
        <small>{row.area}</small>
        <b>PM2.5: {row.observedPM25 != null ? Number(row.observedPM25).toFixed(1) : '—'} → {row.predictedPM25 != null ? Number(row.predictedPM25).toFixed(1) : '—'} µg/m³</b>
        <small>Observed → {selectedHorizonLabel} prediction</small>
        <small>PM10: {row.observedPM10 != null ? Number(row.observedPM10).toFixed(1) : '—'} → {row.predictedPM10 != null ? Number(row.predictedPM10).toFixed(1) : '—'} µg/m³</small>
       </div>)}
       {!areaComparisonData.length && <div><small>Area comparison</small><b>Forecast data unavailable</b></div>}
      </div>
      <h3>PM2.5: latest observation vs forecast</h3>
      <div style={{width:'100%',height:300,marginTop:12}}>
       <ResponsiveContainer width="100%" height="100%">
        <BarChart data={areaComparisonData} margin={{top:10,right:20,left:5,bottom:5}}>
         <CartesianGrid strokeDasharray="3 3" stroke="#334155"/>
         <XAxis dataKey="area" stroke="#94a3b8"/>
         <YAxis stroke="#94a3b8" unit=" µg/m³"/>
         <Tooltip contentStyle={{background:'#111d2e',border:'1px solid #334155',borderRadius:8,color:'#fff'}}/>
         <Legend/>
         <Bar dataKey="observedPM25" name="Latest observed PM2.5" fill="#38bdf8" radius={[4,4,0,0]}/>
         <Bar dataKey="predictedPM25" name={`Predicted PM2.5 (${selectedHorizonLabel})`} fill="#f97316" radius={[4,4,0,0]}/>
        </BarChart>
       </ResponsiveContainer>
      </div>
      <h3>PM10: latest observation vs forecast</h3>
      <div style={{width:'100%',height:300,marginTop:12}}>
       <ResponsiveContainer width="100%" height="100%">
        <BarChart data={areaComparisonData} margin={{top:10,right:20,left:5,bottom:5}}>
         <CartesianGrid strokeDasharray="3 3" stroke="#334155"/>
         <XAxis dataKey="area" stroke="#94a3b8"/>
         <YAxis stroke="#94a3b8" unit=" µg/m³"/>
         <Tooltip contentStyle={{background:'#111d2e',border:'1px solid #334155',borderRadius:8,color:'#fff'}}/>
         <Legend/>
         <Bar dataKey="observedPM10" name="Latest observed PM10" fill="#38bdf8" radius={[4,4,0,0]}/>
         <Bar dataKey="predictedPM10" name={`Predicted PM10 (${selectedHorizonLabel})`} fill="#a78bfa" radius={[4,4,0,0]}/>
        </BarChart>
       </ResponsiveContainer>
      </div>
      <div className="module-note">The blue bars are the latest available hourly observations; the coloured bars are recursive model forecasts. This is a point-in-time comparison, not a historical time-series validation. Only stations returned by the API are included; Pari Chowk and Surajpur are not assigned invented pollution readings.</div>
      <h3>Station-wise latest observations</h3>
      <div className="module-table-wrap"><table className="evaluation-table"><thead><tr><th>Station</th><th>PM2.5</th><th>PM10</th><th>NO₂</th><th>SO₂</th><th>Observed at</th></tr></thead><tbody>
       {(pollutionData.stations?.stations || []).map(st=><tr key={st.station_id}><td>{st.station_id === "site_1541" ? "Knowledge Park III" : st.station_id === "site_5121" ? "Knowledge Park V" : st.station_id}</td><td>{st.latest_readings?.["PM2.5"] ?? "—"}</td><td>{st.latest_readings?.PM10 ?? "—"}</td><td>{st.latest_readings?.NO2 ?? "—"}</td><td>{st.latest_readings?.SO2 ?? "—"}</td><td>{st.period_start ? new Date(st.period_start).toLocaleString() : "—"}</td></tr>)}
       {!pollutionData.stations?.stations?.length && <tr><td colSpan="6">{pollutionState==="loading" ? "Loading station observations…" : pollutionState==="error" ? pollutionError : "No station observations returned."}</td></tr>}
      </tbody></table></div>
      <div className="module-note">API status: {pollutionState}. Map markers represent approximate study-area centres, not verified sensor coordinates. Forecasts are recursive model estimates, not official AQI readings.</div>
     </div>}
    
{active === "Digital twin map" && (
  <div className="card module-card">
    <div className="module-kicker">GREATER NOIDA · ACTUAL SUMO ROAD NETWORK</div>

    <h2>Greater Noida Digital Twin Map</h2>

    <p>
      Interactive geographic visualization using the project's
      original Leaflet map and generated SUMO road geometry.
    </p>

    <div className="module-stat-grid">
      <div>
        <small>Road segments</small>
        <b>4,024</b>
      </div>
      <div>
        <small>Study areas</small>
        <b>4</b>
      </div>
      <div>
        <small>RL-controlled junctions</small>
        <b>1</b>
      </div>
      <div>
        <small>Live synchronization</small>
        <b>No</b>
      </div>
    </div>

    <div
      style={{
        width: "100%",
        marginTop: "24px",
        overflow: "visible",
        borderRadius: "12px",
        border: "1px solid #29384d",
        background: "#111b2a",
        padding: "16px",
        boxSizing: "border-box"
      }}
    >
      <TrafficMap />
    </div>

    <div className="module-note">
      Map geometry comes from the project's saved SUMO road network.
      Traffic overlays and hourly playback use the saved SUMO simulation
      dataset. This is not a live traffic feed.
    </div>

    <a
      href={`${API_BASE}/api/map/html`}
      target="_blank"
      rel="noreferrer"
      style={{
        display: "inline-block",
        marginTop: "12px",
        color: "#3dd9c5"
      }}
    >
      Open map separately ↗
    </a>
  </div>
)}

     {active === "RL signal control" && <div className="card module-card"><div className="module-kicker">REINFORCEMENT LEARNING · PPO</div><h2>RL signal control</h2><p>PPO was evaluated against the existing fixed-time signal program in SUMO. This is a simulation experiment, not deployed signal control.</p>{apiState==="connected" && evaluation ? <><div className="module-stat-grid"><div><small>Queue reduction</small><b>{aggregate?.queue_reduction_percent?.mean?.toFixed(2)}%</b></div><div><small>Waiting reduction</small><b>{aggregate?.waiting_reduction_percent?.mean?.toFixed(2)}%</b></div><div><small>Training decisions</small><b>{training?.actual_timesteps?.toLocaleString()}</b></div><div><small>Evaluation seeds</small><b>{evaluation.seeds?.length}</b></div></div><h3>Seed-by-seed evaluation</h3><div className="module-table-wrap"><table className="evaluation-table"><thead><tr><th>Seed</th><th>Queue reduction</th><th>Waiting reduction</th><th>Fixed crossings</th><th>PPO crossings</th></tr></thead><tbody>{paired.map(r=><tr key={r.seed}><td>{r.seed}</td><td>{r.queue_reduction_percent.toFixed(2)}%</td><td>{r.waiting_reduction_percent.toFixed(2)}%</td><td>{r.fixed_crossings}</td><td>{r.ppo_crossings}</td></tr>)}</tbody></table></div></> : <p>Waiting for backend evaluation: {apiError}</p>}<div className="module-note">{evaluation?.interpretation || "Evaluation results load from the FastAPI backend when available."}</div></div>}
     {active === "Model performance" && <div className="card module-card">
      <div className="module-kicker">MODEL EXPERIMENTS · POLLUTION FORECAST VALIDATION</div>
      <h2>Model performance</h2>
      <p>Chronological hold-out evaluation on the current 29-day dataset from two selected stations.</p>
      <div className="module-table-wrap"><table className="evaluation-table"><thead><tr><th>Target</th><th>Model</th><th>MAE (µg/m³)</th><th>RMSE (µg/m³)</th><th>R²</th></tr></thead><tbody>
       <tr><td>PM2.5</td><td>Random Forest</td><td>24.52</td><td>44.90</td><td>0.763</td></tr>
       <tr><td>PM2.5</td><td>Persistence baseline</td><td>20.37</td><td>37.76</td><td>0.832</td></tr>
       <tr><td>PM10</td><td>Random Forest</td><td>36.13</td><td>61.10</td><td>0.724</td></tr>
       <tr><td>PM10</td><td>Persistence baseline</td><td>33.76</td><td>53.78</td><td>0.786</td></tr>
      </tbody></table></div>
      <div className="module-note">The persistence baseline currently outperforms Random Forest for both pollutants. These are preliminary results from 29 days and two stations, not year-round validation.</div>
      <h3>Traffic speed prediction</h3>
      <div className="module-model-row"><div><b>Random Forest traffic prediction</b><small>Chronological hold-out evaluation</small></div><strong>MAE 8.49 km/h</strong></div>
      <h3>PPO adaptive signal control</h3>
      <div className="module-model-row"><div><b>Training status</b><small>Historical SUMO simulation · 10,240 decisions</small></div><strong>61.29% mean queue reduction</strong></div>
      <div className="module-note">Traffic and PPO values are retained from the project's saved simulation results. Simulation results do not establish real-world deployment performance.</div>
     </div>}
    </section>}
    <footer><div className="footer-brand"><span className="brand-mark mini"><Layers3 size={14}/></span> GREATER NOIDA URBAN DIGITAL TWIN</div><span>Research prototype · Data provenance preserved · v1.0</span><span>Built for CSE · AIML</span></footer>
   </div>
  </main>
 </div>
}

export default App;
