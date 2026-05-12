import React, {useEffect, useMemo, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell, CartesianGrid} from 'recharts'
import {api, login} from './api'
import RiskBadge from './components/RiskBadge'
import './style.css'

function route(){return window.location.hash || '#/'}
function go(path){window.location.hash = path}
function loggedIn(){return Boolean(localStorage.getItem('token'))}
function currentRole(){return localStorage.getItem('role') || ''}
function currentName(){return localStorage.getItem('name') || 'User'}
function logout(){localStorage.clear(); go('#/login')}
function titleCase(value){return String(value || '').replaceAll('_',' ').replace(/\b\w/g, c => c.toUpperCase())}
function asFixed(value, digits=1){const n=Number(value); return Number.isFinite(n) ? n.toFixed(digits) : '0'}
function latestFromCheckins(checkins){return Array.isArray(checkins) && checkins.length ? checkins[0] : null}
function trendRows(checkins, count=12){return Array.isArray(checkins) ? [...checkins].slice(0,count) : []}
function trendSentence(checkins){const rows=trendRows(checkins,7); if(!rows.length)return 'No past results are available yet.'; const avgStress=rows.reduce((a,b)=>a+Number(b.stress_score_pred||0),0)/rows.length; const avgAnxiety=rows.reduce((a,b)=>a+Number(b.anxiety_score_pred||0),0)/rows.length; const latest=rows[0]; return `Recent context from ${rows.length} check ins: average stress ${avgStress.toFixed(1)}, average anxiety ${avgAnxiety.toFixed(1)}, latest risk ${latest.risk_tier || 'unknown'}, latest sleep ${latest.sleep_hours || 'unknown'} hours and latest mood ${latest.mood_state || 'unknown'}.`; }

const roleCopy = {
  student: {
    title: 'Student Portal',
    subtitle: 'View your predicted wellbeing, understand model reasoning, track trends and use the wellbeing chatbot for supportive guidance.',
    chatTitle: 'Student wellbeing chatbot',
    chatIntro: 'Ask questions about your prediction, stress trend, anxiety risk, sleep routine, study pressure or next steps.'
  },
  teacher: {
    title: 'Teacher Support Portal',
    subtitle: 'Review assigned students, identify early warning signs and ask the teacher planning chatbot for student specific improvement actions.',
    chatTitle: 'Teacher improvement chatbot',
    chatIntro: 'Ask for classroom support plans, parent communication ideas, workload adjustments and follow up actions for this student.'
  },
  parent: {
    title: 'Parent View',
    subtitle: 'See your child linked wellbeing summary, daily risk trend and practical home support guidance.',
    chatTitle: 'Parent support chatbot',
    chatIntro: 'Ask for simple home support suggestions based on the child linked prediction and wellbeing trend.'
  },
  counsellor: {
    title: 'Counsellor Workspace',
    subtitle: 'Review escalated student cases, model signals, risk trend, and intervention context before human follow up.',
    chatTitle: 'Counsellor planning chatbot',
    chatIntro: 'Ask for structured follow up preparation, context summary and support planning.'
  },
  admin: {
    title: 'Admin Command Center',
    subtitle: 'Monitor the demo platform, role visibility, cohort analytics, cases and audit ready workflows.',
    chatTitle: 'Planning chatbot',
    chatIntro: 'Ask for implementation, follow up and student support suggestions.'
  }
}

function PredictiveWarning({compact=false}){
  return <div className={compact ? 'warning-strip compact' : 'warning-strip'}>
    <b>Predictive model notice</b>
    <span>This platform estimates wellbeing risk from submitted data. It is not a medical diagnosis, not an emergency service and must be reviewed by a responsible human for serious concerns.</span>
  </div>
}

function PublicShell({children}){
  return <main className="public-shell scene-shell"><TopBar publicMode />{children}</main>
}

function TopBar({publicMode=false}){
  const links = publicMode ? [['#/', 'Home'], ['#/about','About'], ['#/platform','Platform'], ['#/privacy','Privacy'], ['#/login','Login']] : []
  const authed = loggedIn()
  return <header className="topbar glass-surface nav-3d">
    <div className="brand-text" onClick={()=>go(authed ? (currentRole()==='student' ? '#/student-dashboard' : '#/dashboard') : '#/')}>MindBridge AI</div>
    <nav className="topnav">{links.map(([href,label])=><a key={href} href={href}>{label}</a>)}</nav>
    {!publicMode && authed && <div className="account-menu top-account"><span>{currentName()}</span><b>{titleCase(currentRole())}</b><button className="secondary small" onClick={logout}>Logout</button></div>}
  </header>
}

function navForRole(role){
  if(role === 'student') return [['#/student-dashboard','My Wellbeing'], ['#/checkin','Daily Check In'], ['#/interventions','Support Guide']]
  if(role === 'parent') return [['#/dashboard','Parent Summary'], ['#/students','My Child'], ['#/analytics','Progress'], ['#/interventions','Home Support']]
  if(role === 'teacher') return [['#/dashboard','Teacher Overview'], ['#/students','Assigned Students'], ['#/analytics','Class Analytics'], ['#/alerts','Early Warnings'], ['#/checkin','Daily Check In'], ['#/interventions','Action Guide'], ['#/cases','Cases']]
  if(role === 'counsellor') return [['#/dashboard','Counsellor Overview'], ['#/students','Student Reviews'], ['#/alerts','Escalations'], ['#/cases','Cases'], ['#/interventions','Support Guide']]
  return [['#/dashboard','Command Center'], ['#/students','Students'], ['#/analytics','Analytics'], ['#/alerts','Alerts'], ['#/checkin','Daily Check In'], ['#/interventions','Interventions'], ['#/cases','Cases']]
}

function Authed({children}){
  const role = currentRole()
  const nav = navForRole(role)
  return <div className="app-shell scene-shell immersive-app">
    <aside className="sidebar glass-surface sidebar-3d">
      <div className="brand-block"><b>MindBridge AI</b><span>{titleCase(role)} workspace</span></div>
      <nav>{nav.map(([href,label])=><a key={href} href={href}>{label}</a>)}</nav>
      <div className="profile-card depth-card"><b>{currentName()}</b><span>{titleCase(role)}</span></div>
    </aside>
    <main className="page-wrap"><TopBar />{children}</main>
  </div>
}

function PageTitle({title,subtitle,eyebrow}){
  return <div className="page-title">
    <div><p className="eyebrow">{eyebrow || titleCase(currentRole() || 'Platform')}</p><h1>{title}</h1><p>{subtitle}</p></div>
  </div>
}
function Loader(){return <div className="loader depth-card"><b>Loading</b><p>Please wait while the system prepares the page.</p></div>}
function ErrorBox({err}){return <Authed><div className="content-card depth-card"><h2>Request failed</h2><p className="err">{String(err)}</p><button onClick={()=>go('#/login')}>Go to login</button></div></Authed>}

function MentalHealthScene(){
  return <div className="mental-scene" aria-label="Three dimensional wellbeing scene">
    <div className="scene-panel panel-a"><span>Prediction</span><b>Stress and anxiety model</b></div>
    <div className="scene-panel panel-b"><span>Explanation</span><b>Risk factor review</b></div>
    <div className="scene-panel panel-c"><span>Support</span><b>RAG guided next steps</b></div>
    <div className="scene-core refined-core">
      <div className="core-layer layer-one">Student portal</div>
      <div className="core-layer layer-two">Teacher portal</div>
      <div className="core-layer layer-three">Parent view</div>
    </div>
  </div>
}

function HomePage(){return <PublicShell>
  <section className="hero hero-3d">
    <div className="hero-copy">
      <p className="eyebrow">Role based student wellbeing intelligence</p>
      <h1>MindBridge AI for students, teachers, parents and counsellors.</h1>
      <p>A role based predictive wellbeing platform where students can understand their mental health predictions, teachers can review assigned students, parents can see child focused guidance and counsellors can manage escalated support cases.</p>
      <PredictiveWarning />
      <div className="hero-actions"><button onClick={()=>go('#/login')}>Open Demo</button><button className="secondary" onClick={()=>go('#/platform')}>View Platform Details</button></div>
    </div>
    <MentalHealthScene/>
  </section>
  <section className="role-grid">
    <RoleCard title="Student portal" text="Predicted stress and anxiety, model explanation, personal trend and private wellbeing chatbot." />
    <RoleCard title="Teacher portal" text="Assigned student monitoring, early warning list, class analytics and improvement planning chatbot." />
    <RoleCard title="Parent portal" text="Child only summary, practical home support guidance and simplified risk interpretation." />
    <RoleCard title="Counsellor portal" text="Escalated cases, risk context, trend review and structured human follow up support." />
  </section>
</PublicShell>}
function RoleCard({title,text}){return <div className="feature-card depth-card"><h2>{title}</h2><p>{text}</p></div>}
function AboutPage(){return <PublicShell><PageTitle eyebrow="About" title="Built for educational support workflows" subtitle="A full stack AI project for wellbeing prediction, explanation and responsible support."/><section className="content-card depth-card narrow"><p>This platform demonstrates how daily student data, predictive machine learning and retrieval augmented guidance can help schools and colleges identify risk signals early and respond with careful human support.</p><PredictiveWarning /></section></PublicShell>}
function PlatformPage(){return <PublicShell><PageTitle eyebrow="Platform" title="Specialized portals for each role" subtitle="The interface changes according to whether the user is a student, teacher, parent, counsellor or admin."/><section className="details-grid"><RoleCard title="Student experience" text="A self dashboard with predicted wellbeing, personal explanation, trend and supportive chatbot."/><RoleCard title="Teacher experience" text="Class view, assigned students, early warnings, action planning and a teacher focused RAG chatbot."/><RoleCard title="Parent experience" text="Plain language child summary, trend and practical home support guidance."/><RoleCard title="Responsible AI" text="Every dashboard includes a clear notice that the model is predictive and requires human review."/></section></PublicShell>}
function PrivacyPage(){return <PublicShell><PageTitle eyebrow="Privacy" title="Privacy and safety boundaries" subtitle="The project is designed to demonstrate role based visibility and responsible use."/><section className="content-card depth-card narrow"><ul><li>Students see only their own wellbeing dashboard.</li><li>Parents see only linked children.</li><li>Teachers see only assigned students.</li><li>Critical risk must be reviewed by a qualified human.</li><li>The chatbot does not provide medical diagnosis.</li></ul><PredictiveWarning /></section></PublicShell>}

function TestingPage(){return <PublicShell><PageTitle eyebrow="Deep testing" title="Real case testing environment" subtitle="Use scenario driven demo data to test prediction, access control, alerts, cases and RAG chatbots."/><section className="content-card depth-card narrow"><h2>Seed realistic test data</h2><p>Run this from the backend folder after installing requirements.</p><pre>python3.10 -m app.real_case_seed --reset --days 75</pre><h2>Recommended test accounts</h2><div className="demo-logins"><span>admin@example.com with admin123</span><span>teacher.cse@example.com with demo123</span><span>teacher.design@example.com with demo123</span><span>real.student001@example.com with demo123</span><span>real.parent001@example.com with demo123</span><span>counsellor@example.com with demo123</span></div><h2>Scenario types</h2><ul><li>Exam burnout rising</li><li>Recovery after support</li><li>Stable low risk</li><li>Sleep crash</li><li>Missing check ins</li><li>Sudden panic spike</li><li>Intervention not working</li><li>Critical week</li></ul><PredictiveWarning /></section></PublicShell>}

function LoginPage({onLogin}){const [email,setEmail]=useState(''),[password,setPassword]=useState(''),[err,setErr]=useState(''); async function submit(e){e.preventDefault();setErr('');try{const res=await login(email,password);localStorage.setItem('token',res.access_token);localStorage.setItem('role',res.role);localStorage.setItem('name',res.name);onLogin?.();go(res.role==='student'?'#/student-dashboard':'#/dashboard')}catch(ex){setErr(ex.message)}} return <PublicShell><section className="login-page login-only"><div className="login-copy depth-card login-orb-card"><p className="eyebrow">Secure access</p><h1>Login to MindBridge AI</h1><p>Enter your account credentials to open your role specific portal.</p></div><form className="auth-card depth-card auth-3d" onSubmit={submit}><h2>Account login</h2><label>Email<input value={email} onChange={e=>setEmail(e.target.value)} placeholder="Enter your email" autoComplete="username"/></label><label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Enter your password" autoComplete="current-password"/></label><button>Login</button>{err&&<p className="err">{err}</p>}</form></section></PublicShell>}

function useDashboardData(){const [data,setData]=useState(null),[students,setStudents]=useState([]),[err,setErr]=useState(''); async function load(){try{const [d,s]=await Promise.all([api('/dashboard'),api('/students')]);setData(d);setStudents(s)}catch(ex){setErr(ex.message)}} useEffect(()=>{load()},[]); return {data,students,err,load}}
function roleHomeTitle(){return roleCopy[currentRole()] || roleCopy.admin}

function DashboardPage(){const {data,students,err}=useDashboardData(); if(err)return <ErrorBox err={err}/>; if(!data)return <Authed><Loader/></Authed>; const counts=data.risk_counts||{}; const copy=roleHomeTitle(); const high=(counts.high||0)+(counts.critical||0); return <Authed>
  <PageTitle title={copy.title} subtitle={copy.subtitle}/>
  <PredictiveWarning />
  <section className="metric-grid"><Metric label="Visible students" value={students.length}/><Metric label="High or critical risk" value={high}/><Metric label="Moderate risk" value={counts.moderate||0}/><Metric label="Low risk" value={counts.low||0}/></section>
  <section className="dashboard-grid role-sections">
    <div className="content-card depth-card"><h2>{currentRole()==='parent'?'Child wellbeing summary':'Priority students'}</h2><StudentAttentionTable rows={currentRole()==='parent' ? data.students || [] : data.high_risk || []}/></div>
    <div className="content-card depth-card"><h2>Recommended review flow</h2><RoleWorkflow role={currentRole()} /></div>
  </section>
</Authed>}
function Metric({label,value}){return <div className="metric-card depth-card"><span>{label}</span><b>{value}</b></div>}
function StudentAttentionTable({rows}){return <div className="table-wrap"><table><thead><tr><th>Name</th><th>Department</th><th>Risk</th><th>Stress</th><th>Anxiety</th><th>Action</th></tr></thead><tbody>{rows.map(x=><tr key={x.student.id}><td>{x.student.name}</td><td>{x.student.department}</td><td><RiskBadge tier={x.latest?.risk_tier}/></td><td>{asFixed(x.latest?.stress)}</td><td>{asFixed(x.latest?.anxiety)}</td><td><button className="small" onClick={()=>go(`#/students/${x.student.id}`)}>Review</button></td></tr>)}</tbody></table>{!rows.length&&<p>No priority students in the latest visible data.</p>}</div>}
function RoleWorkflow({role}){const lines={student:['Review your predicted wellbeing summary.','Check your stress and anxiety trend.','Use the chatbot for study, sleep and wellbeing support.','Speak with a trusted adult for serious concerns.'],teacher:['Start with early warnings and assigned students.','Open a student detail page and review the model explanation.','Ask the teacher chatbot for improvement actions.','Escalate high concern cases to a counsellor.'],parent:['Review your child summary in plain language.','Focus on sleep, pressure and mood trends rather than one day only.','Use supportive conversation at home.','Contact school staff for repeated high risk signals.'],counsellor:['Review cases and trend context.','Use model output as supporting information only.','Plan human follow up and safeguard critical cases.','Record intervention plan and monitoring status.'],admin:['Validate demo users and role access.','Monitor cohort analytics and cases.','Review audit ready workflows.','Review platform usage and access boundaries.']}[role] || [] ; return <ol className="plain-steps">{lines.map(x=><li key={x}>{x}</li>)}</ol>}

function StudentsPage(){const {students,err}=useDashboardData(); const [q,setQ]=useState(''); if(err)return <ErrorBox err={err}/>; const filtered=students.filter(s=>(s.name+s.roll_no+s.department).toLowerCase().includes(q.toLowerCase())); const role=currentRole(); return <Authed><PageTitle title={role==='parent'?'My Child':'Student Directory'} subtitle={role==='teacher'?'Students assigned to your teacher account.':role==='parent'?'Only child records linked to this parent account are visible.':'Visible student records based on your role.'}/><PredictiveWarning /><section className="content-card depth-card"><div className="toolbar"><input placeholder="Search by name, roll number or department" value={q} onChange={e=>setQ(e.target.value)}/></div><div className="student-card-grid">{filtered.map(s=><button key={s.id} className="student-tile depth-card" onClick={()=>go(`#/students/${s.id}`)}><b>{s.name}</b><span>{s.roll_no}</span><span>{s.department} year {s.academic_year}</span><span>Open wellbeing profile</span></button>)}</div></section></Authed>}

function StudentDashboardPage(){const {students,err}=useDashboardData(); if(err)return <ErrorBox err={err}/>; if(!students.length)return <Authed><PageTitle title="Student Portal" subtitle="No linked student profile was found."/><PredictiveWarning /></Authed>; return <StudentDetailPage id={students[0].id} portalMode />}

function useStudentIntel(id){const [state,setState]=useState({loading:true,err:'',checkins:[],student:null,ex:{factors:[]},forecast:{},sum:{},plan:{actions:[]},timeline:[]}); useEffect(()=>{async function load(){try{const [students,checkins,ex,forecast,sum,plan,timeline]=await Promise.all([api('/students'),api(`/students/${id}/checkins`),api(`/students/${id}/explanation`),api(`/students/${id}/forecast`),api(`/students/${id}/summary`),api(`/students/${id}/intervention-plan`),api(`/students/${id}/timeline`)]); setState({loading:false,err:'',student:students.find(s=>String(s.id)===String(id)),checkins,ex,forecast,sum,plan,timeline:timeline.timeline||[]})}catch(e){setState(s=>({...s,loading:false,err:e.message}))}} load()},[id]); return state}

function StudentDetailPage({id,portalMode=false}){const intel=useStudentIntel(id); if(intel.err)return <ErrorBox err={intel.err}/>; if(intel.loading)return <Authed><Loader/></Authed>; const latest=latestFromCheckins(intel.checkins); const role=currentRole(); const copy=roleCopy[role] || roleCopy.admin; const isStudent=role==='student'; const title=portalMode || isStudent ? 'My Wellbeing Dashboard' : `${intel.student?.name || 'Student'} Wellbeing Profile`; const subtitle=portalMode || isStudent ? roleCopy.student.subtitle : copy.subtitle; return <Authed>
  <div className="student-portal-3d">
  <PageTitle title={title} subtitle={subtitle}/>
  <PredictiveWarning />
  <section className="student-hero depth-card">
    <div><p className="eyebrow">Current model estimate</p><h2>{intel.student?.name || currentName()}</h2><p>{intel.student?.department} year {intel.student?.academic_year}</p></div>
    <div className="risk-stage"><RiskBadge tier={latest?.risk_tier}/><span>Latest date {latest?.checkin_date || 'Not available'}</span></div>
  </section>
  <section className="metric-grid student-metrics"><Metric label="Predicted stress score" value={asFixed(latest?.stress_score_pred)}/><Metric label="Predicted anxiety score" value={asFixed(latest?.anxiety_score_pred)}/><Metric label="Stress level" value={titleCase(latest?.stress_level_pred)}/><Metric label="Anxiety level" value={titleCase(latest?.anxiety_level_pred)}/></section>
  <section className="dashboard-grid">
    <div className="content-card depth-card"><h2>{isStudent?'Why the model estimated this':'Model explanation for review'}</h2>{(intel.ex.factors||[]).slice(0,6).map((f,i)=><div className="factor" key={i}><b>{f.factor}</b><span>{f.reason || f.impact}</span></div>)}{!(intel.ex.factors||[]).length&&<p>No explanation factors available yet.</p>}</div>
    <div className="content-card depth-card"><h2>{isStudent?'Support plan for today':'Recommended support plan'}</h2><p className="intervention-box">{intel.plan.recommended || latest?.recommended_intervention || 'Maintain monitoring and supportive check in.'}</p><ul>{(intel.plan.actions||[]).map((a,i)=><li key={i}>{a}</li>)}</ul></div>
  </section>
  <section className="dashboard-grid">
    <div className="content-card depth-card"><h2>Stress and anxiety trend</h2><ResponsiveContainer width="100%" height={280}><LineChart data={[...intel.checkins].reverse()}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="checkin_date" hide/><YAxis/><Tooltip/><Line dataKey="stress_score_pred" name="Stress"/><Line dataKey="anxiety_score_pred" name="Anxiety"/></LineChart></ResponsiveContainer></div>
    <div className="content-card depth-card"><h2>{isStudent?'Plain language summary':'Student summary'}</h2><p>{isStudent?intel.sum.student_message:intel.sum.teacher_message}</p><div className="forecast-box"><b>Escalation forecast</b><span>{intel.forecast?.risk_escalation?.message || 'Not enough trend data available.'}</span></div><div className="forecast-box"><b>Anomaly signal</b><span>{intel.forecast?.anomaly?.message || 'No anomaly signal available.'}</span></div></div>
  </section>
  <section className="content-card depth-card"><h2>Recent timeline</h2><div className="timeline-list">{(intel.timeline||[]).slice(0,8).map(t=><div className="timeline-item" key={t.date}><b>{t.date}</b><span>{t.event}</span></div>)}</div></section>
  {role==='teacher' && <TeacherPastContext checkins={intel.checkins} student={intel.student} />}
  <ChatBox studentId={id} title={role==='teacher' ? 'Teacher mitigation chatbot for this student' : copy.chatTitle} intro={role==='teacher' ? 'Discuss mitigations for this individual student. The chatbot uses the latest model output, explanation factors, RAG guidance and the student past results as context.' : copy.chatIntro} role={role} checkins={intel.checkins}/>
  </div>
</Authed>}


function TeacherPastContext({checkins,student}){const rows=trendRows(checkins,10); return <section className="content-card depth-card teacher-context-3d"><div><p className="eyebrow">Teacher RAG context</p><h2>Past result context for {student?.name || 'this student'}</h2><p>{trendSentence(checkins)}</p></div><div className="context-pills">{rows.slice(0,6).map(r=><span key={r.id || r.checkin_date}>{r.checkin_date}: risk {r.risk_tier}, stress {asFixed(r.stress_score_pred)}, anxiety {asFixed(r.anxiety_score_pred)}, sleep {asFixed(r.sleep_hours)}</span>)}</div></section>}

function ChatBox({studentId,title,intro,role,checkins}){const [messages,setMessages]=useState([]),[input,setInput]=useState(''),[sessionId,setSessionId]=useState(null),[busy,setBusy]=useState(false); const isTeacher=(role || currentRole())==='teacher'; async function send(e){e?.preventDefault(); if(!input.trim())return; const q=input; setInput(''); setMessages(m=>[...m,{role:'user',content:q}]); setBusy(true); try{const res=await api(`/students/${studentId}/chat`,{method:'POST',body:JSON.stringify({message:q,session_id:sessionId})}); setSessionId(res.session_id); setMessages(m=>[...m,{role:'assistant',content:res.answer,sources:res.sources,safety_note:res.safety_note}])}catch(ex){setMessages(m=>[...m,{role:'assistant',content:ex.message}])} finally{setBusy(false)}} return <section className={isTeacher ? 'content-card chat-card depth-card teacher-chat-3d' : 'content-card chat-card depth-card student-chat-3d'}><div className="chat-heading"><div><p className="eyebrow">{isTeacher ? 'Student specific mitigation planning' : 'Personal wellbeing support'}</p><h2>{title}</h2><p>{intro}</p></div>{isTeacher && <div className="mini-context-card"><b>Past results loaded</b><span>{trendSentence(checkins)}</span></div>}</div><div className="chat-window">{messages.map((m,i)=><div key={i} className={`chat-msg ${m.role}`}><b>{m.role==='user'?'You':'Assistant'}</b><p>{m.content}</p>{m.sources&&<small>Sources: {m.sources.join(', ')}</small>}{m.safety_note&&<small>{m.safety_note}</small>}</div>)}{busy&&<div className="chat-msg assistant"><b>Assistant</b><p>Generating a grounded response from model context, past student results and RAG data.</p></div>}</div><form className="chat-form" onSubmit={send}><input value={input} onChange={e=>setInput(e.target.value)} placeholder={isTeacher?'Ask for mitigation plan, classroom support, parent coordination or follow up steps':'Ask about your prediction, stress, anxiety or next steps'}/><button>Send</button></form></section>}

function AnalyticsPage(){const [data,setData]=useState(null),[err,setErr]=useState(''); useEffect(()=>{api('/cohort-analytics').then(setData).catch(e=>setErr(e.message))},[]); if(err)return <ErrorBox err={err}/>; if(!data)return <Authed><Loader/></Authed>; const riskData=Object.entries(data.risk_counts||{}).map(([name,value])=>({name,value})); return <Authed><PageTitle title={currentRole()==='teacher'?'Class Wellbeing Analytics':'Wellbeing Analytics'} subtitle="Cohort, department and risk pattern analytics for visible students."/><PredictiveWarning /><section className="dashboard-grid"><div className="content-card depth-card"><h2>Risk distribution</h2><ResponsiveContainer width="100%" height={280}><PieChart><Pie data={riskData} dataKey="value" nameKey="name" outerRadius={100} label>{riskData.map((_,i)=><Cell key={i}/>)}</Pie><Tooltip/></PieChart></ResponsiveContainer></div><div className="content-card depth-card"><h2>Department view</h2><ResponsiveContainer width="100%" height={280}><BarChart data={data.departments||[]}><CartesianGrid strokeDasharray="3 3"/><XAxis dataKey="department"/><YAxis/><Tooltip/><Bar dataKey="avg_stress" name="Average stress"/><Bar dataKey="high_risk" name="High risk"/></BarChart></ResponsiveContainer></div></section></Authed>}
function AlertsPage(){const [alerts,setAlerts]=useState(null),[err,setErr]=useState(''); useEffect(()=>{api('/alerts').then(r=>setAlerts(r.alerts)).catch(e=>setErr(e.message))},[]); if(err)return <ErrorBox err={err}/>; if(!alerts)return <Authed><Loader/></Authed>; return <Authed><PageTitle title="Early Warning Review" subtitle="Prioritized signals from latest risk, escalation trend and anomaly checks."/><PredictiveWarning /><section className="content-card depth-card">{alerts.map((a,i)=><div className="alert-row depth-card" key={i}><div><b>{a.student_name}</b><span>{a.title}: {a.reason}</span></div><RiskBadge tier={a.severity}/><button className="small" onClick={()=>go(`#/students/${a.student_id}`)}>Review</button></div>)}{!alerts.length&&<p>No active alerts.</p>}</section></Authed>}
function CasesPage(){const [cases,setCases]=useState(null),[err,setErr]=useState(''); useEffect(()=>{api('/cases').then(setCases).catch(e=>setErr(e.message))},[]); if(err)return <ErrorBox err={err}/>; if(!cases)return <Authed><Loader/></Authed>; return <Authed><PageTitle title="Case Management" subtitle="Human follow up cases for high concern students."/><PredictiveWarning /><section className="content-card depth-card"><div className="table-wrap"><table><thead><tr><th>Student</th><th>Risk</th><th>Status</th><th>Title</th><th>Plan</th></tr></thead><tbody>{cases.map(c=><tr key={c.id}><td>{c.student_id}</td><td><RiskBadge tier={c.risk_level}/></td><td>{c.status}</td><td>{c.title}</td><td>{c.intervention_plan}</td></tr>)}</tbody></table></div>{!cases.length&&<p>No cases yet.</p>}</section></Authed>}
function CheckinPage(){const {students,err,load}=useDashboardData(); if(err)return <ErrorBox err={err}/>; if(!students.length)return <Authed><PageTitle title="Daily Check In" subtitle="Submit today's data."/><PredictiveWarning /><p>No visible students found.</p></Authed>; return <Authed><PageTitle title="Daily Check In" subtitle={currentRole()==='student'?'Submit your own daily academic, lifestyle and mood data.':'Submit or update daily indicators for a visible student.'}/><PredictiveWarning /><SubmitCheckin students={students} onDone={load}/></Authed>}
function SubmitCheckin({students,onDone}){const [form,setForm]=useState({student_id:students[0]?.id,checkin_date:new Date().toISOString().slice(0,10),attendance:90,study_hours:4,assignment_load:5,exam_pressure:6,sleep_hours:6,screen_time:7,caffeine_intake:2,physical_activity:30,facial_emotion:'neutral',mood_state:'neutral',heart_rate:82,previous_intervention:'none',response_score:0,reward_score:0,final_state:'stable'}),[msg,setMsg]=useState(''); const set=(k,v)=>setForm({...form,[k]:v}); async function submit(e){e.preventDefault();try{const numeric=['student_id','attendance','study_hours','assignment_load','exam_pressure','sleep_hours','screen_time','caffeine_intake','physical_activity','heart_rate','response_score','reward_score']; const body={...form}; numeric.forEach(k=>body[k]=Number(body[k])); await api('/daily-checkins',{method:'POST',body:JSON.stringify(body)}); setMsg('Daily check in analyzed and saved successfully.'); onDone?.()}catch(ex){setMsg(ex.message)}} return <form className="content-card form-grid depth-card" onSubmit={submit}><label>Student<select value={form.student_id} onChange={e=>set('student_id',e.target.value)}>{students.map(s=><option key={s.id} value={s.id}>{s.name} from {s.roll_no}</option>)}</select></label>{['checkin_date','attendance','study_hours','assignment_load','exam_pressure','sleep_hours','screen_time','caffeine_intake','physical_activity','heart_rate'].map(k=><label key={k}>{k.replaceAll('_',' ')}<input type={k==='checkin_date'?'date':'number'} step="0.1" value={form[k]} onChange={e=>set(k,e.target.value)}/></label>)}<label>Mood<select value={form.mood_state} onChange={e=>set('mood_state',e.target.value)}>{['happy','neutral','sad','anxious','angry','tired'].map(x=><option key={x}>{x}</option>)}</select></label><label>Facial emotion<select value={form.facial_emotion} onChange={e=>set('facial_emotion',e.target.value)}>{['happy','neutral','sad','angry','fear','tired'].map(x=><option key={x}>{x}</option>)}</select></label><div className="form-actions"><button>Analyze and Save</button>{msg&&<b className={msg.includes('success')?'ok':'err'}>{msg}</b>}</div></form>}
function InterventionsPage(){return <Authed><PageTitle title="Support and Intervention Guide" subtitle="Practical support ideas for students, teachers, parents and counsellors."/><PredictiveWarning /><section className="intervention-grid"><Intervention tier="low" title="Maintain wellbeing" text="Continue healthy routine, consistent sleep, regular activity and balanced study breaks."/><Intervention tier="moderate" title="Observe and support" text="Check pressure, sleep and mood for the next few days and use calm supportive conversation."/><Intervention tier="high" title="Structured follow up" text="Plan teacher check in, parent awareness, academic planning and counsellor readiness if risk continues."/><Intervention tier="critical" title="Immediate human review" text="Escalate to responsible staff or counsellor. Do not rely only on the model output."/></section></Authed>}
function Intervention({tier,title,text}){return <div className={`content-card intervention ${tier} depth-card`}><RiskBadge tier={tier}/><h2>{title}</h2><p>{text}</p></div>}

function Router(){const [r,setR]=useState(route()),[authed,setAuthed]=useState(loggedIn()); useEffect(()=>{const h=()=>{setR(route());setAuthed(loggedIn())}; addEventListener('hashchange',h); if(!location.hash) location.hash='#/'; return()=>removeEventListener('hashchange',h)},[]); const path=r.replace('#',''); const guarded=['/dashboard','/students','/student-dashboard','/analytics','/alerts','/checkin','/cases','/interventions']; if(guarded.some(g=>path.startsWith(g))&&!authed)return <LoginPage onLogin={()=>setAuthed(true)}/>; if(path==='/')return <HomePage/>; if(path==='/about')return <AboutPage/>; if(path==='/platform')return <PlatformPage/>; if(path==='/privacy')return <PrivacyPage/>; if(path==='/testing')return <TestingPage/>; if(path==='/login')return <LoginPage onLogin={()=>setAuthed(true)}/>; if(path==='/dashboard')return <DashboardPage/>; if(path==='/students')return <StudentsPage/>; if(path.startsWith('/students/'))return <StudentDetailPage id={path.split('/').pop()}/>; if(path==='/student-dashboard')return <StudentDashboardPage/>; if(path==='/analytics')return <AnalyticsPage/>; if(path==='/alerts')return <AlertsPage/>; if(path==='/cases')return <CasesPage/>; if(path==='/checkin')return <CheckinPage/>; if(path==='/interventions')return <InterventionsPage/>; return <HomePage/>}

createRoot(document.getElementById('root')).render(<Router />)
