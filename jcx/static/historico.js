"use strict";
if($("autoBackup")){
    const retorno=$("retornoBackup");
    async function backup(acao){
        retorno.textContent="Verificando…";
        try{
            const res=await post("/backup/"+acao,{auto:$("autoBackup").checked});
            if(acao!=="conferir"){location.reload();return;}
            retorno.textContent=["Originais não arquivados · "+res.sem_original,
                "Erros · "+res.erros.length,...res.erros,"Órfãos · "+res.orfaos.length,...res.orfaos].join("\n");
        }catch(e){retorno.textContent=e.message;}
    }
    $("autoBackup").onchange=()=>backup("auto");
    all("[data-backup]").forEach(b=>acao(b,()=>backup(b.dataset.backup)));
}
all("[data-download]").forEach(btn=>acao(btn,async()=>{
    const r=await fetch(btn.dataset.download,{method:"POST",headers:{"Content-Type":"application/json",
        "X-CSRF":document.querySelector("[name=csrf]").content},body:'{"parcial":true}'});
    if(!r.ok)throw new Error((await r.json()).detail);
    const a=document.createElement("a"),h=r.headers.get("Content-Disposition");
    a.download=h.includes("filename*=")?decodeURIComponent(h.split("''")[1]):h.split('"')[1];
    a.href=URL.createObjectURL(await r.blob());a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}));
all("[data-resolver]").forEach(f=>f.onsubmit=async e=>{
    e.preventDefault();
    const dados=Object.fromEntries(new FormData(f));
    for(const k of ["cliente_id","escola_id"])dados[k]=+dados[k]||null;
    try{await post(f.dataset.resolver,dados);location.reload();}catch(ex){alert(ex.message);}
});
all("[data-associar]").forEach(input=>input.onchange=async()=>{
    const file=input.files[0];
    if(!file)return;
    const url="/acervo/xml?tipo="+input.dataset.associar;
    try{
        const r=await post(url,file);
        if(confirm("Preservar XML da nota "+r.numero+"? SHA-256 "+r.sha256)){
            await post(url+"&confirmar=true&preservar=true",file);location.reload();
        }
    }catch(e){alert(e.message);}
});
if($("loteXML")){
    const campo=$("loteXML"),botao=$("confirmarLote"),area=$("previaLote");
    let prontos=[];
    async function processar(arquivos,confirmar){
        campo.disabled=botao.disabled=$("preservar").disabled=true;
        area.replaceChildren();
        const vistos=new Set(),identidades=new Map();
        let erros=0;
        prontos=[];
        for(const file of arquivos){
            const p=document.createElement("p");
            area.append(p);
            try{
                const r=await post("/acervo/xml?confirmar="+confirmar+"&preservar="+$("preservar").checked,file);
                if(identidades.has(r.identidade)&&identidades.get(r.identidade)!==r.sha256){
                    prontos=prontos.filter(x=>x!==identidades.get(r.identidade+"-arquivo"));
                    throw new Error("Conflito de identidade no lote. Ambos retidos para revisão.");
                }
                if(!identidades.has(r.identidade)){
                    identidades.set(r.identidade,r.sha256);
                    identidades.set(r.identidade+"-arquivo",file);
                }
                const situacao=vistos.has(r.sha256)?"Repetido no lote":r.estado;
                p.textContent=[file.name,r.tipo,r.numero,situacao,r.designacao||"Sem designação",r.cliente_id?"Cliente sugerido #"+r.cliente_id:"Cliente pendente",r.escola_id?"Escola sugerida #"+r.escola_id:"Sem escola vinculada",
                    r.fraca?"Identidade fraca · conferir arquivo":"",r.sha256].filter(Boolean).join(" · ");
                if(!r.conflito&&!vistos.has(r.sha256))prontos.push(file);
                if(r.conflito)erros++;
                vistos.add(r.sha256);
            }catch(e){erros++;p.textContent=file.name+" · Inválido ou não gravado · "+e.message;}
        }
        area.prepend((confirmar?"Confirmados":"Prontos")+" · "+prontos.length+" · Erros ou conflitos · "+erros);
        campo.disabled=$("preservar").disabled=false;
        botao.disabled=confirmar||!prontos.length;
    }
    campo.onchange=()=>{
        botao.disabled=true;
        if(campo.files.length>30){area.textContent="Limite de 30 arquivos.";return;}
        processar([...campo.files],false);
    };
    botao.onclick=async()=>{
        const resumo=area.textContent;
        await processar(prontos,true);
        const detalhes=document.createElement("details"),titulo=document.createElement("summary");
        titulo.textContent="Prévia e arquivos não importados";
        detalhes.append(titulo,resumo);area.append(detalhes);
    };
}
