const pad=n=>String(n).padStart(2,'0');
function formatDay(d){
  if(!(d instanceof Date)||!Number.isFinite(d.getTime()))return null;
  return [pad(d.getDate()),pad(d.getMonth()+1),d.getFullYear()].join('/');
}
function parseDay(text){
  if(!/^\d\d\/\d\d\/\d{4}$/.test(text))return;
  const [day,month,year]=text.split('/').map(Number);
  const local=new Date(year,month-1,day,12);
  return formatDay(local)===text?local:undefined;
}
function calendar(start,current){
  const first=parseDay(start);
  const after=n=>first&&new Date(first.getFullYear(),first.getMonth(),first.getDate()+n,12);
  const min=after(1),max=after(90);
  let value=parseDay(current)||min||new Date();
  if(first&&(value<min||value>max))value=min;
  return {value,min,max};
}
module.exports={calendar,formatDay};
