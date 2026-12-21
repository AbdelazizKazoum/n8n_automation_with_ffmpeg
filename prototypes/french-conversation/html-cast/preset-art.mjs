// Fixed appearances on the existing adult rig; eye, mouth and joint anchors stay shared.
export const PRESETS={
  adrien:{identity:'adrien',label:'Adrien',skin:['#b97961','#edb592','#ffe0b7'],iris:'#52756b',lip:'#a65f56',lowerLip:'#ca8272',glasses:false,capStyle:'lucas',
    colors:{casual:'#587e9b',tshirt:'#64928a',striped:'#667d9e',polo:'#a78461',hoodie:'#7b879f',teacher:'#536e85',police:'#35566e'}},
  maxime:{identity:'maxime',label:'Maxime',skin:['#996645','#c99567','#edc693'],iris:'#695333',lip:'#915b49',lowerLip:'#b57b61',glasses:false,capStyle:'lucas',
    colors:{casual:'#8b795c',tshirt:'#698475',striped:'#778ca0',polo:'#a87763',hoodie:'#6d7e91',teacher:'#596d69',police:'#35566e'}},
  karim:{identity:'karim',label:'Karim',skin:['#583a30','#8b5c43','#bd8961'],iris:'#463c2d',lip:'#704537',lowerLip:'#9c6852',glasses:false,capStyle:'lucas',
    colors:{casual:'#477d80',tshirt:'#a47155',striped:'#67839b',polo:'#7b8964',hoodie:'#867392',teacher:'#4f687b',police:'#35566e'}},
  camille:{identity:'camille',label:'Camille',skin:['#764735','#ad7552','#dca572'],iris:'#4b6459',lip:'#9c5052',lowerLip:'#c47770',glasses:false,capStyle:'emma',
    colors:{casual:'#a56477',tshirt:'#7e8e6d',striped:'#7089a3',polo:'#ad8960',hoodie:'#88759b',teacher:'#6c7b9a',police:'#35566e'}}
};

function beard(fill,stubble=false){
  if(stubble){
    const dots=[[167,283],[172,294],[178,307],[185,318],[193,329],[200,342],[211,353],[222,365],[237,377],[252,384],[269,390],[287,393],[305,390],[322,383],[337,375],[350,363],[360,348],[370,331],[376,314]];
    return `<g class="preset-beard" fill="${fill}">
      <path d="M157 266Q170 303 193 317L219 343Q254 369 295 372Q340 369 368 332L383 283Q386 312 373 335Q341 400 292 402Q213 394 172 335Q157 310 157 266Z" opacity=".12"/>
      <path d="M252 308Q273 297 294 305Q316 298 339 310L336 315Q315 309 295 312Q274 307 255 314Z" opacity=".4"/>
      <g opacity=".4">${dots.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="1.5"/><circle cx="${x+5}" cy="${y-5}" r="1.2"/>`).join('')}</g>
    </g>`;
  }
  return `<g class="preset-beard" fill="${fill}">
    <path d="M157 266Q170 303 193 317L219 343Q254 369 295 372Q340 369 368 332L384 283Q395 335 366 378Q334 418 286 415Q211 407 178 354Q153 316 157 266Z"/>
    <path d="M252 308Q273 294 294 304Q316 295 339 310L336 318Q315 310 295 315Q274 309 255 317Z"/>
    <path d="M204 358Q232 395 275 399M315 399Q346 390 359 365" fill="none" stroke="#604735" stroke-width="4" opacity=".6"/>
  </g>`;
}

export function presetPortrait(identity){
  const p=PRESETS[identity];if(!p)throw Error('Unknown preset character');
  const woman=identity==='camille';
  const back=woman?`<path d="M121 185Q111 100 184 74Q272 42 351 90Q400 123 397 210L411 352Q382 392 346 383L156 389Q111 379 98 347Z" fill="#653b2d"/><path d="M120 224Q104 302 123 351M382 217L392 343" fill="none" stroke="#a06240" stroke-width="9"/>`:'';
  const hair={
    adrien:`<path class="preset-hair" d="M128 222Q107 183 126 139Q137 103 180 90Q235 59 294 79Q355 74 386 115Q405 147 390 191L375 214L358 162Q312 182 267 153Q222 180 175 165L154 234Z" fill="#68452f"/><path d="M149 137Q193 101 237 114M219 106Q292 85 351 125" fill="none" stroke="#9e724a" stroke-width="10"/>`,
    maxime:`<path class="preset-hair" d="M128 223Q109 184 129 137L119 110L168 111Q194 65 259 72L283 57L311 80Q376 73 394 124Q407 159 391 195L375 216L359 162Q319 181 276 156Q233 178 181 167L154 237Z" fill="#342d29"/><path d="M161 140Q199 113 240 126M244 112Q294 100 347 129" fill="none" stroke="#65503b" stroke-width="9"/>${beard('#41332b',true)}`,
    karim:beard('#302a27'),
    camille:`<path class="preset-hair" d="M127 220Q107 171 131 125Q163 70 234 72Q323 60 371 112Q400 142 389 201L371 222L353 164Q324 134 299 139Q248 188 176 181L154 243L139 258Z" fill="#75432e"/><path d="M148 151Q206 101 269 111M178 165Q236 147 277 114M318 108Q358 124 375 162" fill="none" stroke="#b2794a" stroke-width="10"/><circle cx="148" cy="305" r="9" fill="#e5bd7c"/><circle cx="148" cy="305" r="4" fill="#8c5e3c"/>`
  }[identity];
  const face=identity==='karim'
    ?'M141 190Q132 129 181 100Q239 64 307 92Q376 107 383 170Q401 215 383 254Q400 292 373 335Q341 400 292 402Q213 394 172 335Q144 297 141 247Z'
    :'M141 190Q150 117 238 111Q342 96 381 170Q401 215 383 254Q400 292 373 335Q341 400 292 402Q213 394 172 335Q144 297 141 247Z';
  return `<svg xmlns="http://www.w3.org/2000/svg" width="470" height="579" viewBox="0 0 470 579" stroke-linecap="round" stroke-linejoin="round"><defs><linearGradient id="preset-face"><stop stop-color="${p.skin[0]}"/><stop offset=".42" stop-color="${p.skin[1]}"/><stop offset="1" stop-color="${p.skin[2]}"/></linearGradient></defs>
    ${back}<path d="${face}" fill="url(#preset-face)"/>
    <path d="M151 220Q112 197 111 242Q113 285 155 286" fill="${p.skin[1]}"/><path d="M137 235Q121 225 129 258" fill="none" stroke="${p.skin[0]}" stroke-width="5"/>
    <path d="M305 217Q306 253 327 273Q318 290 296 280" fill="none" stroke="${p.skin[0]}" stroke-width="5"/>
    <path d="M171 271Q172 329 211 357" fill="none" stroke="${p.skin[0]}" stroke-width="13" opacity=".25"/>
    ${woman?'<ellipse cx="212" cy="284" rx="34" ry="22" fill="#d98272" opacity=".2"/>':''}${hair}</svg>`;
}
