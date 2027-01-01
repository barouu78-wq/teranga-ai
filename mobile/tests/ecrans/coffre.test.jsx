import './coffreMock';
import Storage from '@react-native-async-storage/async-storage';
import * as Secure from 'expo-secure-store';
import * as Coffre from '../../src/coffre';
import {Alert} from 'react-native';

const cv='teranga.document.v1.cv',letter='teranga.document.v1.lettre';
const raw=JSON.stringify({text:'École de Thiès · '+ 'é'.repeat(99960)});
beforeEach(async()=>{await Storage.clear();await Secure.deleteItemAsync();});
afterEach(()=>jest.restoreAllMocks());

test('Migration des deux copies et des conversations sans texte en clair ni permutation',async()=>{
  for(const name of [cv,letter,'teranga.archive.v1.Voyageur.fr'])await Storage.setItem(name,raw);
  await Coffre.migrate();
  for(const name of await Storage.getAllKeys()){
    expect(await Storage.getItem(name)).not.toContain('Thiès');
    expect(await Coffre.getItem(name)).toBe(raw);
  }
  await Storage.setItem(letter,await Storage.getItem(cv));
  await expect(Coffre.getItem(letter)).rejects.toThrow();
});

test('Une panne de clé ou une migration interrompue ne détruit pas les anciennes données',async()=>{
  await Storage.setItem(cv,raw);
  Storage.setItem.mockRejectedValueOnce(Error('disque'));
  await expect(Coffre.migrate()).rejects.toThrow();
  expect(await Storage.getItem(cv)).toBe(raw);
  await Coffre.migrate();
  const saved=await Storage.getItem(cv);
  await Secure.deleteItemAsync();
  await expect(Coffre.getItem(cv)).rejects.toThrow();
  await expect(Coffre.setItem(letter,raw)).rejects.toThrow();
  expect(await Storage.getItem(cv)).toBe(saved);
  expect(await Storage.getItem(letter)).toBeNull();
});

test('Effacement confirmé de toutes les candidatures, discussions et favoris, sans toucher aux autres clés',async()=>{
  for(const name of [cv,letter,'teranga.candidature.v1','teranga.archive.v1.Diaspora.wo','teranga.carnet.v1'])
    await Coffre.setItem(name,'[]');
  await Storage.setItem('teranga.theme.v1','nuit');
  const alert=jest.spyOn(Alert,'alert').mockImplementation(()=>{});
  const done=jest.fn();
  Coffre.confirmErase(done);
  const buttons=alert.mock.calls[0][2];
  expect(buttons.some(b=>b.style==='cancel')).toBe(true);
  expect(await Storage.getAllKeys()).toHaveLength(6);
  await buttons.find(b=>b.style==='destructive').onPress();
  expect(done).toHaveBeenCalledTimes(1);
  expect(await Storage.getAllKeys()).toEqual(['teranga.theme.v1']);
  expect(await Secure.getItemAsync()).toBeNull();
});
