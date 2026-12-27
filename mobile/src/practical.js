// Coordonnées issues de services/trip_planner.py
const coordinates={
  "Dakar": [
    14.7167,
    -17.4677
  ],
  "Diourbel": [
    14.65,
    -16.2333
  ],
  "Fatick": [
    14.3333,
    -16.4167
  ],
  "Kaffrine": [
    14.1059,
    -15.5508
  ],
  "Kaolack": [
    14.15,
    -16.0833
  ],
  "Kédougou": [
    12.56,
    -12.18
  ],
  "Kolda": [
    12.8833,
    -14.95
  ],
  "Louga": [
    15.6167,
    -16.2167
  ],
  "Matam": [
    15.6559,
    -13.2554
  ],
  "Saint-Louis": [
    16.0326,
    -16.4818
  ],
  "Sédhiou": [
    12.7081,
    -15.5569
  ],
  "Tambacounda": [
    13.77,
    -13.67
  ],
  "Thiès": [
    14.7833,
    -16.9167
  ],
  "Ziguinchor": [
    12.5833,
    -16.2667
  ]
};
function convert(input,reverse){
  const value=input.trim();
  if(!/^(?:\d+|\d{1,3}(?:[ \u00a0\u202f]\d{3})+)(?:[.,]\d{1,2})?$/.test(value))return null;
  const amount=Number(value.replace(/\s/g,'').replace(',','.'));
  if(amount>1e10)return null;
  return reverse?Math.round(amount*100/655.957)/100:Math.round(amount*655.957);
}
function weatherURL(city){
  if(!Object.prototype.hasOwnProperty.call(coordinates,city))return null;
  const [lat,lon]=coordinates[city];
  return 'https://api.open-meteo.com/v1/forecast?latitude='+lat+'&longitude='+lon+
    '&timezone=Africa%2FDakar&current=temperature_2m,relative_humidity_2m,wind_speed_10m'+
    '&daily=temperature_2m_min,temperature_2m_max,precipitation_probability_max&forecast_days=4';
}
function forecast(data,now=Date.now()){
  const {current:c,daily:d}=data;
  const stamp=Date.parse(c?.time+'Z');
  if(!Number.isFinite(stamp)||Math.abs(stamp-now)>7200000||!Number.isFinite(c.temperature_2m))
    throw Error('Météo indisponible');
  const days=(Array.isArray(d?.time)?d.time:[]).slice(0,4).map((date,i)=>({
    date,min:d.temperature_2m_min?.[i],max:d.temperature_2m_max?.[i],rain:d.precipitation_probability_max?.[i]
  })).filter(x=>typeof x.date==='string'&&Number.isFinite(x.min)&&Number.isFinite(x.max));
  return {temperature:c.temperature_2m,humidity:c.relative_humidity_2m,wind:c.wind_speed_10m,time:c.time.slice(11,16),days};
}
function previous(last,profile,lang){
  return last&&last.profile===profile&&last.lang===lang?last.messages:[];
}
module.exports={coordinates,convert,forecast,weatherURL,previous};
