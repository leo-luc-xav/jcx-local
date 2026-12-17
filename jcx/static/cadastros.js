"use strict";
function cnpjValido(entrada){
    const s=entrada.trim();
    if(!/^(?:[a-z0-9]{12}\d{2}|[a-z0-9]{2}\.[a-z0-9]{3}\.[a-z0-9]{3}\/[a-z0-9]{4}-\d{2})$/i.test(s))return "";
    const n=s.toUpperCase().replace(/[./-]/g,"");
    if(new Set(n).size===1)return "";
    const pesos=[6,5,4,3,2,9,8,7,6,5,4,3,2];
    for(const i of [12,13]){
        const soma=pesos.slice(13-i).reduce((a,p,j)=>a+p*(n.charCodeAt(j)-48),0);
        if(+n[i]!==((11-soma%11)%11)%10)return "";
    }
    return n;
}
function iniciarFicha(f,aposSalvar){
    const campo=k=>f.elements.namedItem(k);
    const tipo=f.dataset.tipo, id=Number(f.dataset.id)||null;
    const auto=f.querySelector(".auto"), alert=f.querySelector("[role=alert]");
    const fontes={cnpj:"Minha Receita",cep:"ViaCEP"}, buscas={};
    const manuais=new Set(), origens=new Map();
    auto.checked=localStorage.getItem("consultar")!=="nao";
    function liberar(k){
        origens.delete(k);
        campo(k)?.closest(".campo").querySelector(".fonte")?.remove();
    }
    function atribuir(k,v,origem){
        liberar(k);
        campo(k).value=v;
        manuais.delete(k);
        origens.set(k,origem);
        const tag=document.createElement("small");
        tag.className="fonte";tag.textContent=fontes[origem];
        campo(k).after(tag);
    }
    function limpar(origem){
        for(const [k,de] of origens){
            if(de===origem){campo(k).value="";liberar(k);}
        }
    }
    f.addEventListener("input",e=>{
        const k=e.target.name;
        if(k){manuais.add(k);liberar(k);}
    },true);
    for(const btn of f.querySelectorAll("[data-consulta]")){
        const chave=btn.dataset.consulta;
        const input=campo(chave==="cnpj"?"documento":"cep");
        const msg=btn.nextElementSibling;
        const normal=()=>chave==="cnpj" ? cnpjValido(input.value) :
            (/^\d{5}-?\d{3}$/.test(input.value.trim())?input.value.trim().replace("-",""):"");
        let seq=0,timer,ultimo=normal();
        function parar(){
            clearTimeout(timer);seq++;msg.replaceChildren();btn.disabled=false;ultimo="";
        }
        buscas[chave]=parar;
        async function consultar(){
            parar();ultimo=normal();
            if(chave==="cnpj" && campo("natureza").value!=="PJ")return;
            const valor=normal(), ordem=seq;
            if(!valor){msg.textContent=chave.toUpperCase()+" inválido. Confira os dígitos.";return;}
            msg.textContent="Consultando "+fontes[chave]+"…";btn.disabled=true;
            try{
                const r=await post("/consulta/"+chave,{valor,id});
                if(ordem!==seq || valor!==normal() || !f.isConnected)return;
                if(r.existente){
                    const x=r.existente, a=document.createElement("a");
                    msg.textContent="Já cadastrado: "+x.nome+(x.ativo?" (ativo) ":" (inativo) ");
                    a.href="/?area=cadastros&ficha=cliente&id="+x.id;a.target="_blank";a.rel="noopener";
                    a.textContent="Abrir cadastro em outra aba";msg.append(a);return;
                }
                const ignorarEndereco=chave==="cnpj" && r.campos.cep && campo("cep").value &&
                    campo("cep").value.replace("-","")!==r.campos.cep;
                msg.textContent=fontes[chave]+" · Confira as sugestões e complete os campos ausentes.";
                for(const [k,v] of Object.entries(r.campos)){
                    const el=campo(k);
                    if(!el || el.value===v)continue;
                    const endereco=["cep","logradouro","bairro","municipio","uf","ibge","numero","complemento"].includes(k);
                    if(!manuais.has(k) && (!el.value || origens.get(k)===chave) && !(ignorarEndereco&&endereco)){
                        atribuir(k,v,chave);
                    }else{
                        const b=document.createElement("button");
                        b.type="button";
                        const titulo=el.closest("label").firstChild.textContent.trim();
                        b.textContent=titulo+" → "+v;
                        b.onclick=()=>{
                            if(confirm(titulo+"\nAtual: "+(el.value||"vazio")+"\nUsar: "+v+"?")){
                                if(k==="cep"){buscas.cep();limpar("cep");}
                                atribuir(k,v,chave);b.remove();
                            }
                        };
                        msg.append(b);
                    }
                }
            }catch(e){if(ordem===seq)msg.textContent=fontes[chave]+" · "+e.message;}
            finally{if(ordem===seq)btn.disabled=false;}
        }
        btn.onclick=consultar;
        input.addEventListener("input",()=>{
            if(chave==="cnpj" && campo("natureza").value!=="PJ")return;
            const v=normal();
            if(v && ultimo===v)return;
            parar();ultimo=v;limpar(chave);
            if(chave==="cnpj"){
                buscas.cep();limpar("cep");
            }
            if(!v && input.value.replace(/[.\s/-]/g,"").length>=(chave==="cep"?8:14))
                msg.textContent=chave.toUpperCase()+" inválido. Confira os dígitos.";
            if(auto.checked && v && !(id && chave==="cnpj"))timer=setTimeout(consultar,400);
        });
    }
    auto.onchange=()=>{
        for(const outro of document.querySelectorAll(".auto")){
            if(outro!==auto)outro.checked=auto.checked;
        }
        localStorage.setItem("consultar",auto.checked?"sim":"nao");
        Object.values(buscas).forEach(fn=>fn());
    };
    if(tipo==="cliente"){
        const alternar=(mudou)=>{
            const pf=campo("natureza").value==="PF";
            if(mudou){
                buscas.cnpj();buscas.cep();limpar("cnpj");limpar("cep");
                for(const k of ["documento","nome","fantasia","ie"]){campo(k).value="";manuais.delete(k);}
                campo("papel").value="COMUM";
            }
            f.querySelectorAll(".pj,[data-consulta=cnpj]").forEach(el=>el.hidden=pf);
            campo("documento").closest("label").firstChild.textContent=pf?"CPF *":"CNPJ *";
            campo("nome").closest("label").firstChild.textContent=pf?"Nome *":"Razão social *";
        };
        campo("natureza").onchange=()=>alternar(true);
        alternar(false);
    }
    f.closest("dialog")?.addEventListener("close",()=>Object.values(buscas).forEach(fn=>fn()));
    f.onsubmit=async e=>{
        e.preventDefault();
        const campos=Object.fromEntries(new FormData(f));
        for(const k of Object.keys(campos)){
            if(!campos[k]) campos[k]=null;
            else if(k.endsWith("_id")) campos[k]=Number(campos[k]);
            else if(k==="ativo") campos[k]=campos[k]==="True";
        }
        if(id)campos.id=id;
        const btn=f.querySelector("[type=submit]");
        btn.disabled=true;alert.textContent="";
        f.querySelectorAll(".campoErro").forEach(el=>el.remove());
        Object.values(buscas).forEach(fn=>fn());
        try{
            const r=await post("/cadastro/"+tipo,campos);
            if(aposSalvar)await aposSalvar(r);
            else location.href="/?area=cadastros&ficha="+tipo+"&id="+r.id;
        }catch(ex){
            alert.textContent=ex.message;
            const msg=ex.message.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
            const k=Object.keys(campos).find(k=>msg.startsWith(k))||
                (msg.includes("cec")?"cec_id":msg.includes("municipio")?"municipio_id":
                tipo==="empresa"?"cnpj":"documento");
            const el=campo(k);
            if(el){
                const aviso=document.createElement("span");
                aviso.className="campoErro falha";aviso.textContent=ex.message;
                el.closest(".campo").append(aviso);
                el.closest(".campo").querySelector("input:not([type=hidden]),select:not([hidden])")?.focus();
            }
        }finally{btn.disabled=false;}
    };
}
document.querySelectorAll("form.ficha").forEach(f=>iniciarFicha(f));
