// Additional adult portraits use the accepted rig's eye and mouth coordinates.
import {illustratedPortrait} from './portrait-art.mjs';
import {PORTRAIT_STYLES} from './portrait-styles.mjs';
import {PRESETS} from './preset-art.mjs';
export const ADULTS={
  ...PRESETS,
  sophie:{identity:'sophie',label:'Sophie',skin:['#7e463f','#ba7c61','#e4b18b'],iris:'#4e4330',lip:'#8f4b58',lowerLip:'#b46b6c',glasses:false,capStyle:'emma',
    colors:{casual:'#7b83a5',tshirt:'#c48365',striped:'#648b99',polo:'#85966d',hoodie:'#aa7891',teacher:'#6e8295',police:'#35566e'}},
  thomas:{identity:'thomas',label:'Thomas',skin:['#754936','#ae7752','#d9a675'],iris:'#475b48',lip:'#86513f',lowerLip:'#ae7458',glasses:false,capStyle:'lucas',
    colors:{casual:'#a57a4f',tshirt:'#6c8e73',striped:'#647e9b',polo:'#ab755e',hoodie:'#717f99',teacher:'#526d72',police:'#35566e'}}
};

export function adultPortrait(identity){
  if(!Object.hasOwn(ADULTS,identity))throw Error('Unknown adult character');
  return illustratedPortrait(ADULTS[identity],PORTRAIT_STYLES[identity]);
}
