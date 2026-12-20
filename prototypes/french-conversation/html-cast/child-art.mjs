// Child portraits use the shared eye/mouth anchors and connected HTML/CSS rig.
export const CHILDREN={
  girl:{identity:'girl',label:'Léa',child:true,skin:['#c78467','#f4ba91','#ffe3bd'],iris:'#63523a',lip:'#b96a62',lowerLip:'#dc9181',glasses:false,colors:{casual:'#b87597',tshirt:'#cd8476',striped:'#8e83ac',polo:'#78a09a',hoodie:'#bd899e'},scaleFactor:.86},
  boy:{identity:'boy',label:'Hugo',child:true,skin:['#a76b4e','#e3a077','#ffd2a4'],iris:'#466c64',lip:'#ad6655',lowerLip:'#ce8b70',glasses:false,colors:{casual:'#559b98',tshirt:'#d3a05d',striped:'#6a91b4',polo:'#73a082',hoodie:'#638eae'},scaleFactor:.86}
};

export function childPortrait(kind){
  if(!Object.hasOwn(CHILDREN,kind))throw Error('Unknown child character');
  const girl=kind==='girl',p=CHILDREN[kind];
  const hair=girl?`<path d="M124 174Q50 133 47 222Q41 309 90 384Q112 414 138 379Q113 307 136 246Z" fill="#69402f"/><path d="M365 162Q426 127 442 203Q459 282 419 358Q402 385 381 355L377 237Z" fill="#69402f"/><path d="M75 202Q59 282 108 358M414 191Q440 278 409 329" fill="none" stroke="#935e40" stroke-width="8"/>`:'';
  const fringe=girl?`<path d="M127 215Q101 131 165 88Q224 42 321 77Q391 93 399 181L378 208Q356 163 325 157Q262 205 178 175Q159 198 151 240Z" fill="#68402f"/><path d="M154 145Q220 88 302 114Q264 146 204 151" fill="none" stroke="#986446" stroke-width="10" stroke-linecap="round"/><path d="M117 161Q85 132 81 167Q78 191 112 188Q142 216 145 181Q148 147 117 161Z" fill="#d186a8"/><circle cx="116" cy="177" r="11" fill="#f4c49b"/>`:
    `<path d="M127 220Q100 186 125 131L112 98L157 102L160 63L205 83L241 44L270 80Q335 50 376 101Q408 137 396 191L376 213L360 159Q321 187 282 158Q235 187 189 164L154 234Z" fill="#62432e"/><path d="M161 129Q205 97 244 121M261 111Q307 92 345 123" fill="none" stroke="#997145" stroke-width="11" stroke-linecap="round"/>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="470" height="579" viewBox="0 0 470 579" stroke-linecap="round" stroke-linejoin="round">
  <defs><linearGradient id="child-face"><stop stop-color="${p.skin[0]}"/><stop offset=".35" stop-color="${p.skin[1]}"/><stop offset="1" stop-color="${p.skin[2]}"/></linearGradient></defs>
  ${hair}<path d="M142 179Q151 106 241 104Q349 93 382 171Q400 211 386 251Q407 291 375 333Q343 378 286 380Q221 377 181 339Q146 306 142 261Z" fill="url(#child-face)"/>
  <path d="M150 224Q111 203 111 244Q113 278 151 281" fill="${p.skin[1]}"/><path d="M137 237Q122 230 128 253" fill="none" stroke="${p.skin[0]}" stroke-width="4"/>
  <ellipse cx="209" cy="286" rx="32" ry="20" fill="#e88c7e" opacity=".35"/><ellipse cx="362" cy="284" rx="20" ry="17" fill="#e88c7e" opacity=".25"/>
  <path d="M310 239Q313 256 324 266Q311 277 300 269" fill="none" stroke="${p.skin[0]}" stroke-width="4"/>
  <path d="M223 351Q282 381 337 349" stroke="${p.skin[2]}" stroke-width="5" fill="none" opacity=".45"/>${fringe}
  </svg>`;
}

export const childrenCSS=`
.css-character[data-age="child"] .head-art{transform:scale(.66);left:-14px;top:-22px}
.css-character[data-age="child"] .neck{height:75px}
.css-character[data-age="child"] .casual-details{display:none}
.css-character[data-age="child"] .police-hat{display:none}
.kid-details{display:none}
.css-character[data-age="child"][data-outfit="casual"] .kid-details{display:inline}
`;
