// Additional adult portraits use the accepted rig's eye and mouth coordinates.
import {PRESETS,presetPortrait} from './preset-art.mjs';
export const ADULTS={
  ...PRESETS,
  sophie:{identity:'sophie',label:'Sophie',skin:['#7e463f','#ba7c61','#e4b18b'],iris:'#4e4330',lip:'#8f4b58',lowerLip:'#b46b6c',glasses:false,capStyle:'emma',
    colors:{casual:'#7b83a5',tshirt:'#c48365',striped:'#648b99',polo:'#85966d',hoodie:'#aa7891',teacher:'#6e8295',police:'#35566e'}},
  thomas:{identity:'thomas',label:'Thomas',skin:['#754936','#ae7752','#d9a675'],iris:'#475b48',lip:'#86513f',lowerLip:'#ae7458',glasses:false,capStyle:'lucas',
    colors:{casual:'#a57a4f',tshirt:'#6c8e73',striped:'#647e9b',polo:'#ab755e',hoodie:'#717f99',teacher:'#526d72',police:'#35566e'}}
};

export function adultPortrait(identity){
  if(Object.hasOwn(PRESETS,identity))return presetPortrait(identity);
  const p=ADULTS[identity];if(!p)throw Error('Unknown adult character');
  const woman=identity==='sophie';
  const back=woman?`<path d="M135 297Q85 334 91 395Q145 453 218 423L353 417Q420 392 411 321L399 176Q398 83 302 64Q178 33 124 119Q91 175 109 237Z" fill="#332c32"/>`:'';
  const hair=woman?`<path d="M128 225Q100 177 132 120Q166 60 252 68Q343 61 382 124Q406 159 388 209L370 194Q355 147 309 136Q281 192 181 185L157 244L140 258Z" fill="#352c32"/><path d="M145 150Q194 96 260 107M160 173Q221 148 250 112M322 108Q368 122 377 159" stroke="#65504a" stroke-width="10" fill="none" opacity=".7"/><circle cx="147" cy="309" r="8" fill="#e5ba75"/>`:
    `<path d="M128 223Q102 174 131 126Q153 91 189 87Q230 55 278 76Q331 57 366 95Q407 117 398 174L379 211L359 163Q326 184 292 166Q260 188 220 166Q183 192 157 241Z" fill="#302b29"/><g fill="#514034"><circle cx="153" cy="132" r="19"/><circle cx="185" cy="110" r="20"/><circle cx="220" cy="96" r="20"/><circle cx="257" cy="101" r="21"/><circle cx="294" cy="96" r="20"/><circle cx="330" cy="112" r="23"/><circle cx="363" cy="135" r="20"/></g><path d="M157 266Q170 303 193 317L219 343Q254 369 295 372Q340 369 368 332L384 283Q395 335 366 378Q334 418 286 415Q211 407 178 354Q153 316 157 266Z" fill="#47332c"/><path d="M257 307Q276 296 294 305Q314 295 335 309" fill="none" stroke="#47332c" stroke-width="11"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="470" height="579" viewBox="0 0 470 579" stroke-linecap="round" stroke-linejoin="round"><defs><linearGradient id="adult-face"><stop stop-color="${p.skin[0]}"/><stop offset=".42" stop-color="${p.skin[1]}"/><stop offset="1" stop-color="${p.skin[2]}"/></linearGradient></defs>
  ${back}<path d="M141 190Q150 117 238 111Q342 96 381 170Q401 215 383 254Q400 292 373 335Q341 400 292 402Q213 394 172 335Q144 297 141 247Z" fill="url(#adult-face)"/>
  <path d="M151 220Q112 197 111 242Q113 285 155 286" fill="${p.skin[1]}"/><path d="M137 235Q121 225 129 258" fill="none" stroke="${p.skin[0]}" stroke-width="5"/>
  <path d="M305 217Q306 253 327 273Q318 290 296 280" fill="none" stroke="${p.skin[0]}" stroke-width="5"/>
  <path d="M171 271Q172 329 211 357" fill="none" stroke="${p.skin[0]}" stroke-width="13" opacity=".25"/>
  ${woman?'<ellipse cx="212" cy="284" rx="34" ry="22" fill="#d98272" opacity=".28"/><ellipse cx="361" cy="281" rx="20" ry="17" fill="#d98272" opacity=".2"/>':''}${hair}</svg>`;
}
