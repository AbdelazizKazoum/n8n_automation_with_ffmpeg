// Shading for the Reels cast. The animated eyes and mouth are drawn above this SVG.
const adultFace='M138 225C125 149 164 103 228 91C308 75 367 104 383 163C397 199 396 229 384 253C391 281 383 311 368 333C350 371 319 399 291 398C243 394 188 366 159 319C143 291 139 261 138 225Z';
const childFace='M141 227C133 150 171 95 244 92C324 84 369 114 387 176C397 205 398 232 388 254C402 283 389 313 369 335C344 362 316 379 289 380C245 379 192 355 166 323C149 300 141 265 141 227Z';

export function illustratedPortrait({skin,child=false},{back='',front='',details='',face=child?childFace:adultFace,
  hair=['#231c25','#49343a','#8c5b44'],blush='#dc7968',flush=.42,
  nose='M301 222Q308 255 325 274Q325 288 297 288Q309 283 301 222',
  noseDetail='M321 277Q317 287 303 286M283 283Q286 277 292 279',
  noseLight='M311 260Q315 267 319 273'}={}){
  const [shadow,mid,light]=skin;
  const [darkHair,baseHair,litHair]=hair;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="470" height="579" viewBox="0 0 470 579" stroke-linecap="round" stroke-linejoin="round">
  <defs>
    <linearGradient id="face" x1="0" y1=".65" x2=".97" y2=".38">
      <stop stop-color="${shadow}"/><stop offset=".48" stop-color="${mid}"/><stop offset="1" stop-color="${light}"/>
    </linearGradient>
    <linearGradient id="face-shadow" x1="0" y1=".7" x2=".82" y2=".15">
      <stop stop-color="${shadow}"/><stop offset="1" stop-color="${shadow}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="rim" x1=".2" y1="1" x2=".86" y2="0">
      <stop stop-color="${light}" stop-opacity="0"/><stop offset=".57" stop-color="#ffdda4"/><stop offset="1" stop-color="${light}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="blush"><stop stop-color="${blush}"/><stop offset="1" stop-color="${blush}" stop-opacity="0"/></radialGradient>
    <radialGradient id="sheen"><stop stop-color="${light}" stop-opacity=".75"/><stop offset="1" stop-color="${light}" stop-opacity="0"/></radialGradient>
    <linearGradient id="hair" x1="0" y1=".74" x2=".75" y2=".05">
      <stop stop-color="${darkHair}"/><stop offset=".57" stop-color="${baseHair}"/><stop offset="1" stop-color="${litHair}"/>
    </linearGradient>
    <linearGradient id="lock" x1=".12" y1="1" x2=".75" y2=".05">
      <stop stop-color="${baseHair}"/><stop offset=".67" stop-color="${litHair}"/><stop offset="1" stop-color="${baseHair}"/>
    </linearGradient>
    <linearGradient id="glint" x1="0" y1=".8" x2=".95" y2=".13">
      <stop stop-color="${litHair}" stop-opacity="0"/><stop offset=".56" stop-color="${litHair}"/><stop offset="1" stop-color="#ffd393" stop-opacity=".75"/>
    </linearGradient>
    <linearGradient id="gold" x2=".75" y2="1">
      <stop stop-color="#9c5939"/><stop offset=".42" stop-color="#fff6bd"/><stop offset=".75" stop-color="#de9c56"/><stop offset="1" stop-color="#875037"/>
    </linearGradient>
    <clipPath id="face-edge"><path d="${face}"/></clipPath>
  </defs>
  ${back}
  <path d="${face}" fill="url(#face)"/>
  <g clip-path="url(#face-edge)">
    <path d="M109 173Q180 119 273 120Q202 148 184 206C155 281 191 351 277 400L146 392Z" fill="url(#face-shadow)" opacity=".83"/>
    <path d="M380 149Q402 215 383 254Q398 316 336 376" fill="none" stroke="url(#rim)" stroke-width="6" opacity=".62"/>
    <ellipse cx="287" cy="158" rx="91" ry="57" fill="url(#sheen)" opacity=".62"/>
    <path d="M188 209Q212 175 262 193M321 192Q349 175 377 195" fill="none" stroke="${shadow}" stroke-width="8" opacity=".37"/>
    <ellipse cx="216" cy="277" rx="55" ry="37" fill="url(#blush)" opacity="${flush}"/>
    <ellipse cx="363" cy="273" rx="40" ry="32" fill="url(#blush)" opacity="${flush}"/>
    <path d="M211 258Q225 251 248 257M348 253Q359 249 370 252" fill="none" stroke="${light}" stroke-width="4" opacity=".43"/>
    <path d="${nose}" fill="url(#face-shadow)"/>
    <path d="${noseDetail}" fill="none" stroke="${shadow}" stroke-width="3.3" opacity=".85"/>
    <path d="${noseLight}" fill="none" stroke="${light}" stroke-width="4" opacity=".66"/>
    <ellipse cx="291" cy="363" rx="31" ry="12" fill="url(#sheen)" opacity=".48"/>
  </g>
  <path d="M154 221C132 201 108 212 111 241C113 269 134 292 157 287L163 270Z" fill="url(#face)"/>
  <path d="M151 232C136 212 121 222 123 240Q123 251 135 257" fill="none" stroke="${shadow}" stroke-width="4.5"/>
  <path d="M141 237Q151 237 152 248Q148 248 146 256L145 265Q137 256 137 247Z" fill="${shadow}" opacity=".7"/>
  <path d="M119 239Q118 220 132 220M138 271Q145 278 152 276" fill="none" stroke="${light}" stroke-width="4" opacity=".74"/>
  ${front}${details}
  </svg>`;
}

export const freckles = (color, points) => `<g fill="${color}" opacity=".65">${points.map(([x,y,r])=>`<circle cx="${x}" cy="${y}" r="${r}"/>`).join('')}</g>`;

export function beard(stubble=false){
  const edges='M153 262C170 294 192 307 221 320Q241 326 246 316Q240 348 263 362Q291 375 317 362Q341 349 333 321Q362 337 383 279';
  const moustache='M250 309Q269 296 291 305Q315 295 339 310L333 317Q314 309 293 314Q274 307 254 316Z';
  if(stubble){
    const dots=[[167,288,1.5],[174,303,2],[184,315,1.4],[193,328,1.5],[202,337,2],[208,349,1.4],[221,351,1.5],[226,362,2],[238,367,1.5],[250,378,1.6],[263,379,2],[279,385,1.6],[291,390,1.6],[305,379,1.5],[321,376,2],[335,364,1.5],[348,356,1.8],[358,339,1.4],[368,325,2],[375,307,1.5]];
    return `<g fill="#42272d"><path d="${edges}Q393 309 368 335Q335 389 292 398Q223 390 180 339Q156 305 153 262Z" opacity=".17"/><path d="${moustache}" opacity=".31"/>${freckles('#513437',dots)}</g>`;
  }
  return `<g fill="url(#hair)">
    <path d="${edges}Q394 318 367 361Q331 428 280 412Q208 400 174 345Q155 312 153 262Z"/>
    <path d="${moustache}"/>
    <path d="M166 299C203 355 230 377 284 391Q324 401 357 364Q332 411 284 405Q205 385 166 299Z" fill="url(#lock)" opacity=".64"/>
    <path d="M179 318Q193 346 211 356M210 349Q229 372 246 377M249 374Q264 384 286 387M301 389Q324 385 334 376M347 363Q364 343 370 324M260 308Q274 302 285 306M306 306Q319 302 328 309" fill="none" stroke="url(#glint)" stroke-width="3" opacity=".63"/>
  </g>`;
}
