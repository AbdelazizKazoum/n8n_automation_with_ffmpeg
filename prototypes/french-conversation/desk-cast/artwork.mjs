export const BACKGROUNDS={neutral:'Neutral room',reception:'Company reception',police:'Police station',shop:'Shop / service counter'};
export const SPEAKER_LABELS={neutral:['Emma','Lucas'],reception:['Réceptionniste','Lucas'],police:['Police','Lucas'],shop:['Commerçante','Lucas']};

export function backgroundMarkup(){
  const books=['#b77f5e','#6e9793','#d2ae6c','#9b7181','#8ca5b1'];
  const shelves=[0,1].map(row=>`<g transform="translate(90 ${360+row*210})"><rect width="890" height="14" y="135" rx="3" fill="#a27c55"/>${Array.from({length:9},(_,i)=>`<rect x="${18+i*97}" y="${45-i%3*9}" width="65" height="${90+i%3*9}" rx="5" fill="${books[(i+row)%books.length]}"/><rect x="${29+i*97}" y="${68-i%3*9}" width="43" height="20" rx="3" fill="#f4e6ca" opacity=".7"/>`).join('')}</g>`).join('');
  return `<div class="css-room" data-place="neutral"><svg class="desk-background" data-background="neutral" viewBox="0 0 1080 1140" aria-hidden="true">
  <defs><linearGradient id="desk-wall" x2="0" y2="1"><stop stop-color="#f4e7d3"/><stop offset="1" stop-color="#e0c8a8"/></linearGradient><linearGradient id="desk-glass" x2="0" y2="1"><stop stop-color="#a7d0d3"/><stop offset="1" stop-color="#e3e5d1"/></linearGradient></defs>
  <rect width="1080" height="1140" fill="url(#desk-wall)"/><path d="M0 928H1080V1140H0Z" fill="#c8b499"/>
  <g class="background-neutral"><rect x="95" y="332" width="890" height="470" rx="22" fill="#ead9bf" stroke="#d3b995" stroke-width="3"/><path d="M125 770H955" stroke="#c3a889" stroke-width="3"/></g>
  <g class="background-reception">
    <rect x="80" y="292" width="300" height="567" rx="13" fill="#ecede1"/><rect x="95" y="308" width="270" height="535" rx="5" fill="url(#desk-glass)"/>
    <path d="M230 308V843M95 575H365" stroke="#fcf5e5" stroke-width="10"/><path d="M105 735V670H149V626H185V720H220V653H263V701H311V649H357V825H105Z" fill="#91b0ae" opacity=".55"/>
    <rect x="441" y="324" width="518" height="154" rx="17" fill="#fbf4e6"/><circle cx="492" cy="401" r="20" fill="#38796d"/><path d="M487 386L503 401L487 416" stroke="#f5e8c9" stroke-width="5" fill="none"/><text x="541" y="419" font-size="48" font-family="Arial, sans-serif" font-weight="700" fill="#345c53" letter-spacing="4">ACCUEIL</text>
    <path d="M922 900V648" stroke="#658369" stroke-width="11"/><path d="M922 730Q841 699 858 641Q918 650 922 730M925 784Q1000 750 988 689Q925 698 925 784M919 848Q847 811 853 762Q912 772 919 848" fill="#77957a"/><path d="M867 880H977L963 976H880Z" fill="#b38362"/>
  </g>
  <g class="background-police"><rect y="280" width="1080" height="650" fill="#dce7e5"/><path d="M0 480H1080" stroke="#557c90" stroke-width="24"/><rect x="418" y="343" width="342" height="587" rx="10" fill="#86a3ad"/><rect x="439" y="364" width="300" height="546" rx="5" fill="#638697"/><rect x="466" y="390" width="245" height="255" rx="9" fill="#c1d9d8"/><path d="M704 710V770" stroke="#f0d6a5" stroke-width="10"/><rect x="72" y="313" width="300" height="122" rx="11" fill="#f6f2e5"/><path d="M111 344L132 334L153 344L149 380Q132 406 115 380Z" fill="#b7975c"/><text x="179" y="363" fill="#34596c" font-family="Arial, sans-serif" font-size="24" font-weight="700">POLICE</text><text x="179" y="395" fill="#65838a" font-family="Arial, sans-serif" font-size="16">ACCUEIL</text></g>
  <g class="background-shop"><rect x="66" y="300" width="948" height="538" rx="12" fill="#e9d5b5"/>${shelves}<rect x="344" y="303" width="392" height="68" rx="12" fill="#477567"/><text x="540" y="350" text-anchor="middle" font-family="Arial, sans-serif" font-size="36" font-weight="700" letter-spacing="5" fill="#fff1d5">BOUTIQUE</text></g>
  </svg></div>`;
}

// Neutral foreground: no microphone, branding, uniforms or context-specific props.
export function deskMarkup(){return `<svg id="service-desk" viewBox="0 0 1080 1140" aria-hidden="true"><defs>
  <linearGradient id="counter-top" x2="0" y2="1"><stop stop-color="#f5e4c5"/><stop offset="1" stop-color="#dcc3a0"/></linearGradient>
  <linearGradient id="counter-front" x2="1" y2=".3"><stop stop-color="#315d58"/><stop offset=".55" stop-color="#42756a"/><stop offset="1" stop-color="#5c8a79"/></linearGradient></defs>
  <path d="M64 1028H600L724 1072H6Z" fill="#473e3230"/>
  <path d="M70 1018H591Q602 1018 610 1025L716 1067Q727 1075 712 1079H13Q0 1078 7 1068L60 1027Q64 1020 70 1018Z" fill="url(#counter-top)"/>
  <path d="M74 1024H588" stroke="#fff5df" stroke-width="4" stroke-linecap="round"/>
  <path d="M13 1078H712V1140H13Z" fill="url(#counter-front)"/>
  <path d="M13 1078H712V1090H13Z" fill="#b58c64"/><path d="M13 1079H712" stroke="#e4c89e" stroke-width="3"/>
  <path d="M44 1105H680M225 1092V1140M540 1092V1140" stroke="#70998a" stroke-width="2" opacity=".35"/>
  </svg>`;}
