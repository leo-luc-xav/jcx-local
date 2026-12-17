"use strict";
let numeroBusca=0;
function chave(s){
    return s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[.\s/-]/g,"");
}
function busca(select){
    const label=select.closest("label"), container=label.parentElement;
    const box=document.createElement("div"),input=document.createElement("input");
    const menu=document.createElement("div"), limpar=document.createElement("button");
    const id="opcoes-"+(++numeroBusca);
    box.className="busca";menu.className="opcoes";menu.id=id;menu.hidden=true;
    label.htmlFor=input.id="busca-"+(select.id||select.name+"-"+numeroBusca);
    input.autocomplete="off";input.setAttribute("role","combobox");
    input.setAttribute("aria-controls",id);input.setAttribute("aria-autocomplete","list");
    menu.setAttribute("role","listbox");input.placeholder="Digite para procurar";
    limpar.type="button";limpar.textContent="×";limpar.setAttribute("aria-label","Limpar "+select.dataset.busca);
    input.required=select.required;select.required=false;select.hidden=true;
    label.after(box);box.append(input,limpar,menu);
    let opcoes=[],indice=-1;
    function fechar(){
        menu.hidden=true;indice=-1;
        input.removeAttribute("aria-activedescendant");
        input.setAttribute("aria-expanded","false");
        input.value=select.value?select.selectedOptions[0].text:"";
        input.title=input.value;
        input.disabled=limpar.disabled=select.disabled;
        limpar.hidden=select.disabled;
    }
    function escolher(v){
        const mudou=select.value!==v;
        select.value=v;fechar();
        if(mudou)select.dispatchEvent(new Event("input",{bubbles:true}));
    }
    function filtrar(q){
        menu.replaceChildren();indice=-1;
        opcoes=[...select.options].filter(o=>o.value&&!o.hidden&&!o.disabled&&
            chave(o.text+" "+(o.dataset.busca||"")).includes(chave(q)));
        if(!opcoes.length)menu.textContent="Nenhum resultado";
        opcoes.forEach((o,i)=>{
            const el=document.createElement("div");
            el.id=id+"-"+i;el.setAttribute("role","option");el.textContent=o.text;
            el.onmousedown=e=>e.preventDefault();
            el.onclick=()=>escolher(o.value);
            menu.append(el);
        });
        menu.hidden=false;input.setAttribute("aria-expanded","true");
        const r=box.getBoundingClientRect();
        menu.classList.toggle("acima",r.bottom>innerHeight-295 && r.top>245);
    }
    input.onfocus=()=>{input.select();filtrar("");};
    input.onclick=()=>{if(menu.hidden)filtrar("");};
    input.oninput=e=>{e.stopPropagation();filtrar(input.value);};
    input.onblur=fechar;
    input.oninvalid=()=>{if(!select.value)input.setCustomValidity("Escolha um registro da lista.");};
    select.addEventListener("input",()=>input.setCustomValidity(""));
    input.onkeydown=e=>{
        if(e.key==="Escape"&&!menu.hidden){e.preventDefault();e.stopPropagation();fechar();}
        if(e.key==="Enter"){
            e.preventDefault();
            if(indice>=0)escolher(opcoes[indice].value);
            else fechar();
        }
        if(["ArrowDown","ArrowUp"].includes(e.key)){
            e.preventDefault();
            if(menu.hidden)filtrar("");
            if(!opcoes.length)return;
            indice=e.key==="ArrowDown"?(indice+1)%opcoes.length:(indice<=0?opcoes.length:indice)-1;
            [...menu.children].forEach((el,i)=>el.setAttribute("aria-selected",i===indice));
            input.setAttribute("aria-activedescendant",menu.children[indice].id);
            menu.children[indice].scrollIntoView({block:"nearest"});
        }
    };
    limpar.onclick=()=>escolher("");
    select.sincronizar=fechar;
    select.addEventListener("input",fechar);
    fechar();
}
function ativarBuscas(raiz){
    raiz.querySelectorAll("select[data-busca]").forEach(busca);
    raiz.querySelectorAll("[data-rapido]").forEach(btn=>acao(btn,()=>rapido(btn)));
}
async function rapido(btn){
    const tipo=btn.dataset.rapido;
    const contexto=btn.dataset.papel||$("modalidade")?.value||"";
    const resposta=await fetch("/rapido/"+tipo+"?contexto="+contexto);
    if(!resposta.ok)throw new Error("Não foi possível abrir a ficha.");
    const dialog=document.createElement("dialog");
    dialog.className="rapido";
    dialog.innerHTML=await resposta.text();
    const cancelar=document.createElement("button");
    cancelar.className="cancelar";cancelar.textContent="Cancelar";
    dialog.prepend(cancelar);document.body.append(dialog);
    const f=dialog.querySelector("form");
    ativarBuscas(dialog);
    iniciarFicha(f,r=>{
        const escola=tipo==="escola";
        const destino=btn.dataset.papel ? btn.closest(".campo").querySelector("select") :
            $(escola?"escola_id":"cliente_id");
        let selecionado=false;
        if(r.ativo){
            for(const el of all("select[data-busca]")){
                if(escola!==(el.id==="escola_id"))continue;
                if(el.name==="cec_id"&&r.papel!=="CEC")continue;
                if(el.name==="municipio_id"&&r.papel!=="MUNICIPIO")continue;
                const opt=new Option(r.nome+" · "+(r.designacao||r.documento),r.id);
                opt.dataset.natureza=r.natureza||"";
                opt.dataset.busca=[r.bairro,r.cre,r.cnpj_cec,r.fantasia].join(" ");
                opt.hidden=el.id==="cliente_id"&&$("modalidade").value==="PF"&&r.natureza!=="PF";
                el.add(opt);
                if(el===destino&&!el.disabled&&!opt.hidden){
                    el.value=r.id;selecionado=true;
                    el.dispatchEvent(new Event("input",{bubbles:true}));
                }
            }
        }
        dialog.close();
        if(!selecionado){
            const aviso=btn.closest("form")?.querySelector("[role=alert]")||$("erro");
            aviso.textContent="Cadastro salvo. A seleção foi mantida conforme a modalidade e o vínculo da escola.";
        }
    });
    cancelar.onclick=()=>{if(!f.querySelector("[type=submit]").disabled)dialog.close();};
    dialog.oncancel=e=>{if(f.querySelector("[type=submit]").disabled)e.preventDefault();};
    const y=scrollY;
    dialog.onclose=()=>{dialog.remove();btn.focus({preventScroll:true});window.scrollTo(0,y);};
    dialog.showModal();
}
ativarBuscas(document);
