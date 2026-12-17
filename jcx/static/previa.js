const b=document.getElementById("imprimir");
async function atual(){
    try{
        const r=await fetch("/conferir/"+document.body.dataset.id);
        if(r.ok && (await r.json()).chave===document.body.dataset.chave) return true;
    }catch{}
    document.body.className="invalida";
    document.getElementById("situacao").textContent="Prévia vencida ou indisponível. Volte ao editor.";
    b.disabled=true;
    return false;
}
b.onclick=async()=>{if(await atual())window.print();};
window.onfocus=atual;
window.onpageshow=atual;
setInterval(atual,3000);
