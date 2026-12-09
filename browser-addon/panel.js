const status=document.querySelector("#status");
async function send(message){
  try{
    const result=await chrome.runtime.sendMessage({target:"audio",...message});
    status.textContent=result?.ok?"Готово":(result?.error||"Сначала включите расширение во вкладке ChatGPT");
  }catch{status.textContent="Сначала включите расширение во вкладке ChatGPT";}
}
for(const button of document.querySelectorAll("[data-mode]")) button.onclick=()=>send({type:"mode",mode:button.dataset.mode});
document.querySelector("#play").onclick=async()=>{
  const file=document.querySelector("#file").files[0];
  if(!file || file.size>5*1024*1024){status.textContent="Выберите файл не больше 5 МБ";return;}
  const reader=new FileReader();
  reader.onerror=()=>{status.textContent="Не удалось прочитать файл";};
  reader.onload=()=>send({type:"play",data:String(reader.result).split(",",2)[1]});
  reader.readAsDataURL(file);
};
