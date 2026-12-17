"use strict";
// A rolagem pode mudar a alça sob o ponteiro antes de dragstart.
let pressionada=null, arrastando=null;
document.addEventListener("mousedown",e=>{
    pressionada=e.target.closest(".alca")?.closest("tr")||null;
},true);
document.addEventListener("mouseup",()=>{pressionada=null;});
function finalizarArraste(){
    all(".destino-antes,.destino-depois,.origem").forEach(el=>el.classList.remove("destino-antes","destino-depois","origem"));
    pressionada=arrastando=null;
}
function alca(tr,celula){
    const b=document.createElement("button");
    b.className="alca";b.draggable=true;b.textContent="⠿";
    b.title="Arrastar para reordenar ou usar Alt + ↑ / ↓";b.setAttribute("aria-label",b.title);
    b.ondragstart=e=>{
        if(!pressionada?.isConnected){e.preventDefault();return;}
        arrastando=pressionada;
        e.dataTransfer.setData("text/plain","item");e.dataTransfer.effectAllowed="move";
        arrastando.classList.add("origem");
    };
    b.onkeydown=e=>{
        if(e.altKey&&["ArrowUp","ArrowDown"].includes(e.key)){
            e.preventDefault();
            celula.querySelector('[aria-label="'+(e.key==="ArrowUp"?"Subir":"Descer")+'"]').click();
            b.focus();
        }
    };
    b.ondragend=finalizarArraste;
    tr.ondragover=e=>{
        if(!arrastando)return;
        e.preventDefault();e.dataTransfer.dropEffect="move";
        all(".destino-antes,.destino-depois").forEach(el=>el.classList.remove("destino-antes","destino-depois"));
        if(arrastando!==tr)tr.classList.add(arrastando.rowIndex>tr.rowIndex?"destino-antes":"destino-depois");
    };
    tr.ondrop=e=>{
        if(!arrastando)return;
        e.preventDefault();
        if(tr!==arrastando){
            if(arrastando.rowIndex>tr.rowIndex)tr.before(arrastando);
            else tr.after(arrastando);
            numerar();mudou();
        }
        finalizarArraste();
    };
    celula.append(b);
}
