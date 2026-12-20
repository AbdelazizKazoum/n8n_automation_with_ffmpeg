// Live HTML/CSS rig: original podcast portraits, newly drawn body and full sleeves.
export const CAST={
  emma:{label:'Emma',skin:['#d77961','#ffb58d','#ffe1ad'],iris:'#276361',lip:'#a93343',glasses:false,colors:{casual:'#de7960',teacher:'#d76d59',police:'#35566e'}},
  lucas:{label:'Lucas',skin:['#9d513f','#d9855d','#f9b67d'],iris:'#815234',lip:'#8c3a3c',glasses:true,colors:{casual:'#288989',teacher:'#547a83',police:'#35566e'}}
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
  return `<svg class="complete-arm ${side} ${front?'arm-front':'arm-back'}" data-part="${side}-complete-arm" viewBox="0 0 340 650" aria-hidden="true">
    <defs>${clothGradient(key+'-cloth')}<linearGradient id="${key}-skin"><stop stop-color="var(--skin-shadow)"/><stop offset=".48" stop-color="var(--skin-mid)"/><stop offset="1" stop-color="var(--skin-light)"/></linearGradient>${front?`<clipPath id="${key}-clip" class="forearm-clip"><path/><circle r="34"/></clipPath>`:''}</defs>
    <g ${front?`clip-path="url(#${key}-clip)"`:''}><path class="sleeve-shape" fill="url(#${key}-cloth)"/><path class="elbow-fold"/></g>
    <g class="wrist-assembly">${handDrawing(key)}<path class="sleeve-cuff" d="M-17 -18Q-3 -20 9 -18L9 18Q-4 20 -17 18Z"/><path class="cuff-stitch" d="M-12 -16V16M5 -15V15"/><g class="cuff-buttons"><circle cx="-3" cy="10" r="1.8"/><circle cx="-3" cy="3" r="1.8"/><circle cx="-3" cy="-4" r="1.8"/></g></g>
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
  </svg></div>`;}

function portrait(source,id){return source.replace(/id="([^"]+)"/g,(_,name)=>`id="${id}-portrait-${name}"`).replace(/url\(#([^)]+)\)/g,(_,name)=>`url(#${id}-portrait-${name})`).replace('<svg ','<svg class="portrait-svg" ');}

export function characterMarkup(id,mirrored,portraitSource){
  const p=CAST[id];if(!p||!portraitSource)throw new Error('Missing podcast character');
  const variables=`--skin-shadow:${p.skin[0]};--skin-mid:${p.skin[1]};--skin-light:${p.skin[2]};`;
  return `<div class="css-character" data-character="${id}" data-outfit="casual" data-mirrored="${mirrored}" style="${variables}"><div class="orientation"><div class="puppet" data-part="body">
    ${fullArm(id,'far')}${fullArm(id,'near')}<div class="neck" data-part="neck"></div>${body(id)}${fullArm(id,'near',true)}
    <div class="head" data-part="head"><div class="head-art">${portrait(portraitSource,id)}<svg class="eyes-svg" viewBox="0 0 470 579" aria-hidden="true"></svg><svg class="mouth-svg" viewBox="0 0 110 66" aria-hidden="true"></svg></div></div>
  </div></div></div>`;
}
