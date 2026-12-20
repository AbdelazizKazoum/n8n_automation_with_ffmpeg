// Vertical podcast sets: the original Emma/Lucas rig, with separate room and props.
export function podcastRoom(setting='warm'){
  const palettes={warm:['#ece2cd','#c9b397','#264e47','#c69e65'],night:['#182d43','#293e55','#112838','#d5a66e'],daylight:['#f2ebdb','#d7cfb7','#6b8b81','#b58c5d']};
  const [wall,floor,panel,trim]=palettes[setting]||palettes.warm;
  const slats=Array.from({length:25},(_,i)=>`<path d="M${40+i*42} 294V950"/>`).join('');
  const acoustic=[82,656].map(x=>`<rect x="${x}" y="336" width="342" height="542" rx="28" fill="${panel}"/><path d="M${x+46} 372V839M${x+106} 372V839M${x+166} 372V839M${x+226} 372V839M${x+286} 372V839" stroke="${wall}" stroke-width="4" opacity=".16"/>`).join('');
  const window=setting==='daylight'?`<rect x="226" y="302" width="628" height="586" rx="38" fill="#b1d4d2" stroke="#faf5e8" stroke-width="20"/><path d="M247 767L332 646L411 710L525 589L634 685L755 565L834 654V876H247Z" fill="#92b3a8"/><path d="M540 312V878M237 586H844" stroke="#faf5e8" stroke-width="12"/>`:acoustic;
  return `<svg id="podcast-room" class="podcast-room" data-podcast-set="${Object.hasOwn(palettes,setting)?setting:'warm'}" viewBox="0 0 1080 1140" aria-label="Podcast recording studio">
  <defs><linearGradient id="pod-wall" x2="0" y2="1"><stop stop-color="${wall}"/><stop offset="1" stop-color="${floor}"/></linearGradient><radialGradient id="pod-light"><stop stop-color="#f9cf81" stop-opacity=".35"/><stop offset="1" stop-color="#f9cf81" stop-opacity="0"/></radialGradient></defs>
  <rect width="1080" height="1140" fill="url(#pod-wall)"/>
  <g stroke="${trim}" stroke-width="5" opacity=".18">${slats}</g>${window}
  <rect x="462" y="340" width="156" height="86" rx="18" fill="${panel}" stroke="${trim}" stroke-width="2"/>
  <g stroke="${trim}" stroke-width="8" stroke-linecap="round"><path d="M494 377V390M517 363V404M540 354V411M563 363V404M586 377V390"/></g>
  <ellipse cx="541" cy="750" rx="120" ry="255" fill="url(#pod-light)"/>
  <path d="M0 976H1080V1140H0Z" fill="${floor}"/><path d="M0 976H1080" stroke="${trim}" stroke-width="5" opacity=".55"/>
  <g fill="${panel}"><path d="M40 967V826Q-2 801 10 746Q56 762 40 826Q96 802 87 759Q48 771 40 826Z"/><path d="M1025 970V823Q974 792 986 742Q1036 757 1025 823Q1080 791 1069 746Q1030 771 1025 823Z"/></g>
  <path d="M7 954H76L64 1030H19ZM992 954H1059L1048 1030H1004Z" fill="${trim}"/>
  </svg>`;
}

export function podcastTable(){
  return `<svg id="service-desk" class="podcast-table" viewBox="0 0 1080 1140" aria-label="Podcast table">
  <defs><linearGradient id="pod-table-top" x2="0" y2="1"><stop stop-color="#efc995"/><stop offset="1" stop-color="#c99460"/></linearGradient><linearGradient id="pod-table-front"><stop stop-color="#244e49"/><stop offset="1" stop-color="#3d7164"/></linearGradient></defs>
  <path d="M24 1030L126 984H954L1056 1030V1056H24Z" fill="url(#pod-table-top)"/><path d="M24 1055H1056V1140H24Z" fill="url(#pod-table-front)"/>
  <path d="M36 1035H1044" stroke="#f7dfb1" stroke-width="4"/><path d="M65 1073H1015" stroke="#b59465" stroke-width="3"/>
  <g fill="#fbefce" stroke="#c79e70" stroke-width="3"><path d="M172 964H225L221 1014Q198 1024 177 1014Z"/><path d="M225 975Q247 969 244 990Q242 1003 223 999" fill="none"/><path d="M856 964H909L905 1014Q882 1024 861 1014Z"/><path d="M909 975Q931 969 928 990Q926 1003 907 999" fill="none"/></g>
  <path d="M475 983L548 973L593 999L518 1011Z" fill="#f8efd9"/><path d="M492 984L549 979M501 990L559 985M510 997L566 992" stroke="#b6ab91" stroke-width="2"/>
  </svg>`;
}

export function podcastMicrophones(){
  const mic=(x,flip)=>`<g transform="translate(${x} 0) scale(${flip} 1)"><ellipse cx="0" cy="1025" rx="47" ry="9" fill="#182d37" opacity=".25"/><path d="M-38 1019H38L24 1005H-24Z" fill="#25383f"/><path d="M0 1007V949L-23 909" fill="none" stroke="#293b43" stroke-width="10" stroke-linecap="round"/><path d="M-43 853V889Q-43 920-15 920Q13 920 13 889V853" stroke="#ba9569" stroke-width="6" fill="none"/><rect x="-37" y="793" width="45" height="111" rx="22" fill="#21333e" stroke="#d1aa74" stroke-width="3"/><path d="M-25 810H-4M-25 823H-4M-25 836H-4M-25 849H-4M-25 862H-4" stroke="#75918f" stroke-width="3" stroke-linecap="round"/><circle cx="-14" cy="886" r="3" fill="#e8bb74"/></g>`;
  return `<svg id="podcast-microphones" viewBox="0 0 1080 1140" aria-label="Two recording microphones">${mic(483,1)}${mic(597,-1)}</svg>`;
}

export const podcastCSS=`
.podcast-room{position:absolute;inset:0;width:1080px;height:1140px}
#podcast-microphones{position:absolute;inset:0;width:1080px;height:1140px;z-index:22;pointer-events:none}
body.podcast-scene #css-stage>.css-room{visibility:hidden}
body.podcast-scene #desk-foreground .css-character{z-index:10}
body.podcast-scene .police-hat{display:none}
body.artwork .podcast-room{display:none}
`;
