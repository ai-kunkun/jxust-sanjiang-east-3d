const paths={
 sun:'M12 2v2m0 16v2M2 12h2m16 0h2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41 M16.5 12a4.5 4.5 0 1 1-9 0 4.5 4.5 0 0 1 9 0Z',
 dusk:'M3 17h18M6 20h12M6 14a6 6 0 0 1 12 0M1 13h2m18 0h2M4 6l2 2m12 0 2-2M12 2v3',
 moon:'M21.3 14A9.5 9.5 0 1 1 10.1 2.6 8.2 8.2 0 0 0 21.3 14ZM18 2v6m-3-3h6',
 snow:'M12 2v20M9 4l3 3 3-3M9 20l3-3 3 3M3 7l18 10M3 17 21 7M3 11l4-1-1-4m12 12-1-4 4-1M3 13l4 1-1 4m12-12-1 4 4 1',
 rain:'M6 15a5 5 0 1 1 .6-10 6.5 6.5 0 0 1 12 3A3.6 3.6 0 0 1 19 15M9 14l-2 5m7-5-3 7m7-7-2 5',
 up:'m6 15 6-6 6 6',down:'m6 9 6 6 6-6',left:'m15 6-6 6 6 6',right:'m9 6 6 6-6 6',
 mute:'M3 9h4l5-4v14l-5-4H3ZM16 10l5 5m-5 0 5-5',
 sound:'M3 9h4l5-4v14l-5-4H3ZM16 9a5 5 0 0 1 0 6m3-9a9 9 0 0 1 0 12',
 camera:'M4 7h3l2-3h6l2 3h3q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V9Q2 7 4 7ZM16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
 expand:'M3 9V4h5M16 4h5v5M3 15v5h5m8 0h5v-5',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM9.2 9a2.94 2.94 0 0 1 5.8.55c0 2-3 2.1-3 4.05m0 3h.01',
 pin:'M19.5 10c0 5.6-7.5 12-7.5 12S4.5 15.6 4.5 10a7.5 7.5 0 1 1 15 0ZM14.6 10a2.6 2.6 0 1 1-5.2 0 2.6 2.6 0 0 1 5.2 0Z',
 map:'m2 6 6-3 8 3 6-3v15l-6 3-8-3-6 3ZM8 3v15m8-12v15',
 out:'M10 5h9v9m0-9L5 19',drag:'M5 13V7a7 7 0 0 1 14 0v6a7 7 0 1 1-14 0Zm7-8v4',
 walk:'M15 4a1.8 1.8 0 1 1-3.6 0A1.8 1.8 0 1 1 15 4ZM5 12l1-3 5-2 3 1 2 4 4 1m-8-5-2 6 4 3 1 5M4 21l4-2 2-5',
 fly:'m3 10 18-7-7 18-3-8-8-3Zm8 3L21 3',
 pano:'M2 7c0-4 20-4 20 0s-20 4-20 0Zm0 0v10c0 2 5 3 10 3m10-13v10q0 2-6 3m-1-3-3 3 3 3',
 drone:'M9 12h6l2 4H7l2-4ZM2 8h7m6 0h7M5.5 8v4l3 1m10-5v4l-3 1M10 16v2h4v-2M5 19l2-3m12 3-2-3M3 5h5m8 0h5',
 ride:'M2 18q6 0 9-8C14 2 19 4 22 15M2 22q7 0 11-10 3-7 7 5M7 20v2m5-7v7m6-11v11M3 11l4 2 2-4-4-2Z',
 pause:'M8 5v14m8-14v14',play:'M6 4l14 8-14 8Z',reverse:'M4 10l5-5M4 10l5 5m-5-5h12a5 5 0 0 1 0 10h-5',
 restart:'M4 3v6h6M4 9a9 9 0 1 1 0 7',exit:'M12 4H4v16h8m-3-8h13m-5-5 5 5-5 5',
 eye:'M2 12q10-16 20 0-10 16-20 0Zm13 0a3 3 0 1 0-6 0 3 3 0 0 0 6 0Z',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6',
 x:'M5 5l14 14M19 5 5 19',focus:'M12 2v4m0 12v4M2 12h4m12 0h4m2 0a8 8 0 1 1-16 0 8 8 0 1 1 16 0Zm-7 0a1 1 0 1 1-2 0 1 1 0 1 1 2 0Z',
 check:'M4 12l5 5L20 6'
}
export function icon(name){return '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.83" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>'}
export function setIcon(el,name){el.innerHTML=icon(name)}
export function icons(){for(const el of document.querySelectorAll('[data-icon]'))setIcon(el,el.dataset.icon)}
