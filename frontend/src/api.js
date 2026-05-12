const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'
export function token(){ return localStorage.getItem('token') }
export async function api(path, options={}){
  const res = await fetch(API + path, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(token()?{Authorization:`Bearer ${token()}`}:{}) , ...(options.headers||{}) }
  })
  if(!res.ok) throw new Error((await res.json()).detail || 'Request failed')
  return res.json()
}
export async function login(email,password){ return api('/auth/login',{method:'POST',body:JSON.stringify({email,password})}) }
