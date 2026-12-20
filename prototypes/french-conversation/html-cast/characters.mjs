// Live HTML/CSS rig: original podcast portraits, newly drawn body and full sleeves.
import {outfitDetails} from './wardrobe.mjs';
export const CAST={
  emma:{identity:'emma',label:'Emma',skin:['#d77961','#ffb58d','#ffe1ad'],iris:'#276361',lip:'#a93343',lowerLip:'#ec5a56',glasses:false,colors:{casual:'#de7960',tshirt:'#c86c63',striped:'#567f99',polo:'#9c7d9f',hoodie:'#689185',teacher:'#d76d59',police:'#35566e'}},
  lucas:{identity:'lucas',label:'Lucas',skin:['#9d513f','#d9855d','#f9b67d'],iris:'#815234',lip:'#8c3a3c',lowerLip:'#b45445',glasses:true,colors:{casual:'#288989',tshirt:'#4c8d89',striped:'#6b819b',polo:'#b7895d',hoodie:'#567c69',teacher:'#547a83',police:'#35566e'}}
};

function clothGradient(id){return `<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="40" y1="310" x2="310" y2="445"><stop stop-color="var(--cloth-dark)"/><stop offset=".27" stop-color="var(--cloth-mid)"/><stop offset=".67" stop-color="var(--cloth)"/><stop offset="1" stop-color="var(--cloth-light)"/></linearGradient>`;}

function handDrawing(id){
  return `<g transform="scale(.28) translate(-249 -181)">
    <path class="rest-hand" d="M246 153L317 151Q352 147 372 133Q392 118 401 126Q407 133 380 151L441 164Q455 171 448 180Q468 189 458 197Q473 202 460 212L443 214Q455 227 434 229L344 215L304 207L251 211Z" fill="url(#${id}-skin)"/>
    <path class="rest-hand hand-lines" d="M448 180L393 167M457 197L388 185M444 214L383 201"/>
    <path class="explain-hand" d="M240 158L320 149Q340 123 365 124L428 88Q448 85 443 103L390 144Q423 145 418 164Q432 173 418 186Q417 210 401 211Q389 229 358 210L296 209L239 198Z" fill="url(#${id}-skin)"/>
    <path class="explain-hand hand-lines" d="M390 144L369 152Q353 173 383 166L416 162M380 168Q368 185 387 186H415M386 187Q379 205 405 207"/>
  </g>`;
}

function fullArm(id,side,front=false){
  const key=`${id}-${side}-${front?'front':'back'}`;
  const skinStops='<stop stop-color="var(--skin-shadow)"/><stop offset=".48" stop-color="var(--skin-mid)"/><stop offset="1" stop-color="var(--skin-light)"/>';
  return `<svg class="complete-arm ${side} ${front?'arm-front':'arm-back'}" data-part="${side}-complete-arm" viewBox="0 0 340 650" style="--bare-arm:url(#${key}-bare-skin)" aria-hidden="true">
    <defs>${clothGradient(key+'-cloth')}<linearGradient id="${key}-skin" class="hand-skin">${skinStops}</linearGradient><linearGradient id="${key}-bare-skin" class="bare-skin" gradientUnits="userSpaceOnUse">${skinStops}</linearGradient><linearGradient id="${key}-wrist-skin" gradientUnits="userSpaceOnUse" x1="0" y1="-18" x2="0" y2="18">${skinStops}</linearGradient><clipPath id="${key}-short-clip" class="short-cloth-clip"><path/></clipPath>${front?`<clipPath id="${key}-clip" class="forearm-clip"><path/><circle r="34"/></clipPath>`:''}</defs>
    <g class="arm-skin-paint" ${front?`clip-path="url(#${key}-clip)"`:''}><path class="sleeve-shape" fill="url(#${key}-cloth)"/><path class="elbow-fold"/></g>
    <g class="short-sleeve-paint"><path class="short-sleeve-shape" fill="url(#${key}-cloth)"/><path class="short-sleeve-stripe" clip-path="url(#${key}-short-clip)"/><path class="short-sleeve-hem"/></g>
    <g class="wrist-assembly"><path class="bare-wrist-bridge" d="M-5 -8.5C0 -9 8 -8 13 -6L13 7C7 9 0 9 -5 8.5Z" fill="url(#${key}-wrist-skin)"/>${handDrawing(key)}<path class="sleeve-cuff" d="M-17 -18Q-3 -20 9 -18L9 18Q-4 20 -17 18Z"/><path class="cuff-stitch" d="M-12 -16V16M5 -15V15"/><g class="cuff-buttons"><circle cx="-3" cy="10" r="1.8"/><circle cx="-3" cy="3" r="1.8"/><circle cx="-3" cy="-4" r="1.8"/></g></g>
  </svg>`;
}

function body(id){return `<div class="torso" data-part="torso"><svg class="body-svg" viewBox="0 0 340 650" aria-hidden="true"><defs>${clothGradient(id+'-body-cloth')}</defs>
  <path class="body-outline" d="M66 552L61 351Q59 310 84 291Q106 275 134 257Q170 282 207 257L248 278Q283 295 282 342L278 552Z" fill="url(#${id}-body-cloth)"/>
  <path d="M91 290Q72 336 80 407L86 552H66L61 351Q59 310 84 291Z" fill="var(--cloth-dark)" opacity=".24"/>
  <path d="M249 285Q277 310 272 366L268 552H278L282 342Q283 303 249 285Z" fill="var(--cloth-dark)" opacity=".14"/>
  <g class="casual-details">
    <path d="M134 257Q169 289 207 257L219 274Q171 320 122 274Z" fill="var(--cloth-dark)"/>
    <path d="M129 273Q171 307 213 273" fill="none" stroke="var(--cloth-light)" stroke-width="3.5"/>
    <path d="M130 280Q170 311 212 280" fill="none" stroke="var(--cloth-mid)" stroke-width="8" stroke-dasharray="1.5 4"/>
    <path d="M91 327Q103 370 98 414M246 328Q238 368 242 415M99 497Q171 512 244 497" class="garment-fold"/>
  </g>
  <g class="teacher-details">
    <path d="M134 259Q169 291 207 259L215 552H127Z" fill="#fff0d3"/>
    <path d="M137 257L105 283L119 318L108 340L163 444L151 307Z M205 257L241 284L223 318L236 341L182 445L192 307Z" fill="var(--cloth-dark)"/>
    <path d="M135 264L115 285L130 319L119 339L159 423M207 264L231 285L213 319L225 340L187 424" fill="none" stroke="var(--cloth-light)" stroke-width="3"/>
    <path d="M151 310Q161 373 170 450L163 552M192 310Q181 373 170 450L177 552" fill="none" stroke="var(--cloth-dark)" stroke-width="2" opacity=".45"/>
    <path d="M218 391H252L250 398H218Z M91 477L127 481M215 481L253 477" fill="var(--cloth-dark)"/>
    <path d="M90 330Q101 372 97 423M248 331Q238 374 243 423" class="garment-fold"/>
    <circle cx="170" cy="463" r="4.3" fill="#efcf85"/><circle cx="172" cy="510" r="4.3" fill="#efcf85"/>
  </g>
  <g class="police-details">
    <path d="M134 257L115 279L144 319L171 292L198 319L229 278L207 257L171 280Z" fill="var(--cloth-light)" stroke="var(--cloth-dark)" stroke-width="2"/>
    <path d="M171 302V552" stroke="var(--cloth-dark)" stroke-width="5"/>
    <path d="M91 287L118 274L123 283L97 297M224 275L251 289L245 298L218 284" fill="#c4cccd"/>
    <path d="M104 371H142V409L123 419L104 409Z M211 371H250V409L230 419L211 409Z" fill="var(--cloth-dark)"/>
    <path d="M106 379H140M213 379H248" stroke="var(--cloth-light)" stroke-width="3"/>
    <path d="M113 344L123 340L133 344L131 359Q123 370 115 359Z" fill="#edc579" stroke="#b08a4e" stroke-width="1.5"/>
    <circle cx="171" cy="341" r="2.7" fill="#efdfc3"/><circle cx="171" cy="383" r="2.7" fill="#efdfc3"/><circle cx="171" cy="425" r="2.7" fill="#efdfc3"/><circle cx="171" cy="467" r="2.7" fill="#efdfc3"/>
    <path d="M91 330Q101 374 97 428M250 330Q239 374 243 428" class="garment-fold"/>
  </g>
  <path d="M99 290Q85 303 82 328M243 289Q259 305 262 330" fill="none" stroke="var(--cloth-light)" stroke-width="2" opacity=".45"/>
  <g class="kid-details"><path d="M132 259Q170 289 209 259L215 280Q170 312 125 280Z" fill="var(--cloth-dark)"/><path d="M142 286L146 337M197 286L193 337" stroke="#f9e9be" stroke-width="4" stroke-linecap="round"/><path d="M132 422Q170 443 209 422V455Q170 470 132 455Z" fill="var(--cloth-dark)" opacity=".45"/><path d="M170 345L177 359L193 361L181 373L184 389L170 381L156 389L159 373L147 361L163 359Z" fill="#f6d58e"/></g>
  ${outfitDetails()}
  </svg></div>`;}

// Each cap follows its portrait's hairline in the 470 × 579 head space.
const POLICE_CAPS = {
  emma: {
    crown: 'M92 106C85 79 109 39 155 19C209 -4 293 -4 351 11C391 21 416 45 412 72C409 89 396 103 379 114C306 128 170 130 92 106Z',
    seam: 'M99 84C129 109 278 121 396 86',
    band: 'M103 98C174 125 307 122 392 94L388 121C320 149 175 151 106 125Z',
    visor: 'M178 140C247 147 333 139 388 121C407 133 404 148 385 157C345 175 243 176 200 156Q185 151 178 140Z',
    visorEdge: 'M202 152C249 170 348 169 386 152Q398 146 399 139',
    cord: 'M170 130C225 144 325 134 374 114',
    buckle: [170, 130],
    badge: 'translate(285 67) rotate(-4)',
  },
  lucas: {
    crown: 'M95 109C75 88 87 54 114 34C157 0 242 -6 311 4C367 11 419 31 426 60C431 82 419 97 401 108C319 126 165 132 95 109Z',
    seam: 'M94 87C149 115 303 115 414 81',
    band: 'M93 102C174 125 323 119 409 99L399 126C329 149 170 151 96 129Z',
    visor: 'M161 141C236 150 335 144 399 126C420 138 418 151 399 161C350 180 244 177 190 158Q171 153 161 141Z',
    visorEdge: 'M187 151C239 173 349 173 397 156Q409 150 411 144',
    cord: 'M152 135C217 146 331 137 385 118',
    buckle: [152, 135],
    badge: 'translate(285 65) rotate(-3)',
  },
};

function policeHat(id,identity=id){
  const {crown,seam,band,visor,visorEdge,cord,buckle,badge}=POLICE_CAPS[identity]||POLICE_CAPS[id];
  return `<svg class="police-hat" viewBox="0 0 470 579" aria-hidden="true">
    <defs>
      <linearGradient id="${id}-cap-cloth" x2=".76" y2="1">
        <stop stop-color="var(--cloth-light)"/><stop offset=".44" stop-color="var(--cloth)"/><stop offset="1" stop-color="var(--cloth-dark)"/>
      </linearGradient>
      <linearGradient id="${id}-cap-visor" x2=".28" y2="1">
        <stop stop-color="#3d5265"/><stop offset="1" stop-color="#172433"/>
      </linearGradient>
    </defs>
    <path class="hat-outline" d="${crown}" fill="url(#${id}-cap-cloth)"/>
    <path class="hat-seam" d="${seam}"/>
    <path class="hat-outline" d="${visor}" fill="url(#${id}-cap-visor)"/>
    <path class="hat-seam" d="${visorEdge}"/>
    <path class="hat-outline hat-band" d="${band}"/>
    <path class="hat-cord" d="${cord}"/>
    <circle class="hat-pin" cx="${buckle[0]}" cy="${buckle[1]}" r="4.5"/>
    <g transform="${badge}">
      <path class="hat-pin" d="M-16 -11L0 -17L16 -11L14 5Q11 14 0 19Q-11 14 -14 5Z"/>
      <path class="hat-emblem" d="M0 -9L2.6 -2.9L9.2 -2.5L4 1.8L5.7 8.2L0 4.6L-5.7 8.2L-4 1.8L-9.2 -2.5L-2.6 -2.9Z"/>
    </g>
  </svg>`;
}

function portrait(source,id){return source.replace(/id="([^"]+)"/g,(_,name)=>`id="${id}-portrait-${name}"`).replace(/url\(#([^)]+)\)/g,(_,name)=>`url(#${id}-portrait-${name})`).replace('<svg ','<svg class="portrait-svg" ');}

export function characterMarkup(id,mirrored,portraitSource,character=CAST[id]){
  const p=character;if(!p||!portraitSource)throw new Error('Missing podcast character');
  const variables=`--skin-shadow:${p.skin[0]};--skin-mid:${p.skin[1]};--skin-light:${p.skin[2]};`;
  return `<div class="css-character" data-character="${id}" data-identity="${p.identity||id}" data-age="${p.child?'child':'adult'}" data-outfit="casual" data-mirrored="${mirrored}" style="${variables}"><div class="orientation"><div class="puppet" data-part="body">
    ${fullArm(id,'far')}${fullArm(id,'near')}<div class="neck" data-part="neck"></div>${body(id)}${fullArm(id,'near',true)}
    <div class="head" data-part="head"><div class="head-art">${portrait(portraitSource,id)}${policeHat(id,p.capStyle||p.identity||id)}<svg class="eyes-svg" viewBox="0 0 470 579" aria-hidden="true"></svg><svg class="mouth-svg" viewBox="0 0 110 66" aria-hidden="true"></svg></div></div>
  </div></div></div>`;
}
