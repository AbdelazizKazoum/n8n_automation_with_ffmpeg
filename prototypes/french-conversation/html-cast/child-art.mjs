// Child portraits use the shared eye/mouth anchors and connected HTML/CSS rig.
import {illustratedPortrait} from './portrait-art.mjs';
import {PORTRAIT_STYLES} from './portrait-styles.mjs';
export const CHILDREN={
  girl:{identity:'girl',label:'Léa',child:true,skin:['#c78467','#f4ba91','#ffe3bd'],iris:'#63523a',lip:'#b96a62',lowerLip:'#dc9181',glasses:false,colors:{casual:'#b87597',tshirt:'#cd8476',striped:'#8e83ac',polo:'#78a09a',hoodie:'#bd899e'},scaleFactor:.86},
  boy:{identity:'boy',label:'Hugo',child:true,skin:['#a76b4e','#e3a077','#ffd2a4'],iris:'#466c64',lip:'#ad6655',lowerLip:'#ce8b70',glasses:false,colors:{casual:'#559b98',tshirt:'#d3a05d',striped:'#6a91b4',polo:'#73a082',hoodie:'#638eae'},scaleFactor:.86}
};

export function childPortrait(kind){
  if(!Object.hasOwn(CHILDREN,kind))throw Error('Unknown child character');
  return illustratedPortrait(CHILDREN[kind],PORTRAIT_STYLES[kind]);
}

export const childrenCSS=`
.css-character[data-age="child"] .head-art{transform:scale(.66);left:-14px;top:-22px}
.css-character[data-age="child"] .neck{height:75px}
.css-character[data-age="child"] .casual-details{display:none}
.css-character[data-age="child"] .police-hat{display:none}
.kid-details{display:none}
.css-character[data-age="child"][data-outfit="casual"] .kid-details{display:inline}
`;
