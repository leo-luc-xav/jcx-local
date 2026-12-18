"use strict";
const $ = id => document.getElementById(id);
const all = s => [...document.querySelectorAll(s)];
const editor = $("editor");
const erro = msg => $("erro").textContent = msg;
async function post(url, data) {
    const resp = await fetch(url, {method:"POST", headers:{
        "Content-Type":data instanceof Blob?"application/octet-stream":"application/json", "X-CSRF":document.querySelector("[name=csrf]").content
    }, body:data instanceof Blob?data:JSON.stringify(data)});
    const result = await resp.json();
    if (!resp.ok) throw new Error(result.detail || "Falha ao salvar.");
    return result;
}
function acao(el, fn) {
    el.onclick = async () => {
        el.disabled = true;
        erro("");
        try { await fn(); } catch(e) { erro(e.message); }
        finally { el.disabled = false; }
    };
}
all("[data-novo]").forEach(b => acao(b, async () => {
    const d = await post("/novo",{tipo:b.dataset.novo});
    location.href="/?id="+d.id;
}));
all("[data-acao]").forEach(b => acao(b, async () => {
    const {id,v} = b.closest("tr").dataset;
    if (b.dataset.acao==="arquivar" && !confirm("Arquivar este rascunho?")) return;
    const res=await post("/documento/"+id+"/"+b.dataset.acao,{versao:+v,confirmar:true});
    if (res.id) location.href="/?id="+res.id;
    else location.reload();
}));
let selecionou=false;
let versao=Number(editor?.dataset.v), pendente=false, gravando=false, timer;
const rota=a=>"/documento/"+editor.dataset.id+"/"+a;
function status(msg,falha=false){
    $("status").textContent=msg;
    $("rodapeStatus").textContent=msg;
    $("status").classList.toggle("falha",falha);
}
function modalidade(limpar){
    const modo=$("modalidade").value, pf=modo==="PF", livre=pf||modo==="DIRETA";
    $("cliente_id").disabled=!livre;
    for(const opt of $("cliente_id").options) opt.hidden=!!opt.value && pf && opt.dataset.natureza!=="PF";
    $("escola_manual").parentElement.hidden=!pf;
    if(limpar){
        if(livre) $("escola_id").value="";
        $("cliente_id").value="";
        $("escola_manual").value="";
    }
    $("escola_id").sincronizar?.();
    $("cliente_id").sincronizar?.();
}
function mudou(){
    pendente=true;
    status("Alterações pendentes");
    clearTimeout(timer);
    timer=setTimeout(salvar,550);
}
function endereco(x){
    return x ? [x.logradouro,x.numero,x.complemento,x.bairro,x.municipio,x.uf,x.cep].filter(Boolean).join(", ") : "A definir";
}
async function salvar(){
    if(gravando || !pendente) return;
    clearTimeout(timer);
    gravando=true;
    pendente=false;
    status("Salvando…");erro("");
    try{
        const data={versao, modalidade:$("modalidade").value, escola_id:+$("escola_id").value||null,
            escola_manual:$("escola_manual").value,adicionais:$("adicionais").value};
        if(!$("cliente_id").disabled) data.cliente_id=+$("cliente_id").value||null;
        const linhas=all("#itens tr");
        if($("servico")){
            data.servico=Object.fromEntries(all("[data-servico]").map(el=>[el.dataset.servico,el.value]));
        }else{
            data.itens=linhas.map(lerLinha);
            data.ordem=linhas.map(tr=>tr.dataset.id?Number(tr.dataset.id):null);
        }
        data.selecionou=selecionou;
        const d=await post(rota("salvar"),data);
        versao=d.versao;
        linhas.forEach((tr,i)=>tr.dataset.id=d.itens[i].id);
        if(!pendente){
            selecionou=false;
            $("cliente_id").value=d.cliente_id||"";
            $("cliente_id").sincronizar();
            $("info").textContent=d.informacoes;
            $("fiscal").textContent=endereco(d.cliente);
            $("escolar").textContent=endereco(d.escola);
            if(d.servico)$("total").textContent=d.servico.valor?moeda(d.servico.valor.replace(",",".")):"Valor a informar";
            else atualizarTotais(d.itens);
            status("Salvo");
        }
    }catch(e){
        const editou=pendente;
        pendente=true;
        status(e.message.startsWith("Conflito")?"Conflito":"Erro ao salvar",true);
        const m=e.message.match(/^Linha (\d+) · (.*)/);
        if(m){
            const tr=$("itens").rows[+m[1]-1];
            const campo=/NCM/i.test(m[2])?"ncm":/quantidade/i.test(m[2])?"quantidade":"unitario";
            const input=tr?.querySelector("[name="+campo+"]");
            if(input){input.classList.add("invalido");input.title=m[2];}
        }
        erro(e.message+" Conteúdo mantido. Tente salvar ou copie as alterações antes de recarregar.");
        if(!editou) return;
    }finally{gravando=false;}
    if(pendente) await salvar();
}
if(editor){
    modalidade(false);
    for(const k of ["fiscal","escolar"]) $(k).textContent=$("end-"+k).content.textContent;
    editor.oninput=e=>{
        if(e.target.id==="modalidade") modalidade(true);
        if($("servico") && ["modalidade","escola_id","cliente_id"].includes(e.target.id)){
            for(const campo of all("[data-servico=nome],[data-servico=endereco]"))campo.value="";
        }
        if(["modalidade","escola_id","cliente_id"].includes(e.target.id)){
            selecionou=true;
            if($("cliente_id").disabled) $("cliente_id").value="";
            $("cliente_id").sincronizar();
            for(const k of ["fiscal","escolar","info"]) $(k).textContent="A conferir";
        }
        mudou();
    };
    $("tentar").onclick=salvar;
    $("recarregar").onclick=()=>{
        if(gravando){erro("Aguarde a gravação antes de recarregar.");return;}
        if(confirm("Recarregar e descartar mudanças locais?")){pendente=gravando=false;location.reload();}
    };
    window.onbeforeunload=e=>{
        if(pendente||gravando){e.preventDefault();e.returnValue=true;}
    };
}
function moeda(valor){
    if(valor==null) return "—";
    const [r,c=""]=String(valor).split(".");
    return "R$ "+r.replace(/\B(?=(\d{3})+(?!\d))/g,".")+","+c.padEnd(2,"0");
}
function lerLinha(tr){
    const obj=JSON.parse(tr.dataset.extra);
    for(const i of tr.querySelectorAll("input,textarea")) obj[i.name]=i.value;
    return obj;
}
function lerItens(){return all("#itens tr").map(lerLinha);}
function linha(item={}){
    const tr=document.createElement("tr");
    tr.dataset.id=item.id||"";
    tr.dataset.extra=JSON.stringify({codigo:item.codigo,unidade:item.unidade,ncm:item.ncm});
    const campos={descricao:"Descrição",quantidade:"Quantidade",unitario:"Preço unitário"};
    if(editor.dataset.tipo!=="ORC_SERVICO") campos.ncm="NCM";
    for(const [k,t] of Object.entries(campos)){
        const input=document.createElement(k==="descricao"?"textarea":"input");
        if(k==="descricao")input.rows=1;
        input.name=k;input.value=item[k]??"";
        input.setAttribute("aria-label",t);
        if(k==="unitario") input.value=input.value.replace(".",",");
        input.oninput=()=>{tr.querySelector(".subtotal").textContent="…";$("total").textContent="Recalculando…";};
        tr.insertCell().append(input);
    }
    tr.insertCell().className="subtotal";
    const a=tr.insertCell();
    alca(tr,a);
    for(const [nome,titulo,fn] of [
        ["↑","Subir",()=>tr.previousElementSibling?.before(tr)],
        ["↓","Descer",()=>tr.nextElementSibling?.after(tr)],
        ["＋","Repetir",()=>tr.after(linha(lerLinha(tr)))],
        ["×","Excluir",()=>tr.remove()]]){
        const b=document.createElement("button");
        b.textContent=nome;b.title=titulo;b.setAttribute("aria-label",titulo);
        b.onclick=()=>{fn();numerar();mudou();if(b.isConnected)b.focus();};
        a.append(b);
    }
    return tr;
}
function numerar(){
    all("#itens tr").forEach((tr,i)=>{
        for(const el of tr.querySelectorAll("input,textarea")) el.id=el.name+"-"+(i+1);
    });
}
function atualizarTotais(itens){
    let total=0n,falta=false;
    all("#itens .subtotal").forEach((el,i)=>{
        const valor=itens[i].total;
        el.textContent=moeda(valor);
        if(valor==null) falta=true;
        else total+=BigInt(valor.replace(".",""));
    });
    const s=String(total).padStart(3,"0");
    $("total").textContent=itens.length+" itens · "+(falta?"Parcial ":"Total ")+moeda(s.slice(0,-2)+"."+s.slice(-2));
    all(".invalido").forEach(el=>{el.classList.remove("invalido");el.title="";});
}
function desenhar(itens){
    $("itens").replaceChildren(...itens.map(linha));
    numerar();atualizarTotais(itens);
}
function pronto(){
    if(pendente||gravando) throw new Error("Aguarde o salvamento ou corrija os campos antes de continuar.");
}
if(editor && $("dados")){
    desenhar(JSON.parse($("dados").textContent));
    $("inserir").onclick=()=>{
        const tr=linha();$("itens").append(tr);numerar();tr.querySelector("textarea").focus();mudou();
    };
}
if($("importar")){
    const dialog=$("planilha");
    let tabela,arquivo,seq=0;
    function resultado(msg){$("resultado").textContent=msg;}
    function invalidar(){
        seq++;$("aplicar").disabled=true;resultado("");
    }
    function abrir(){
        pronto();invalidar();
        $("arquivo").value=$("colar").value="";
        $("amostra").hidden=true;dialog.showModal();
    }
    acao($("importar"),abrir);
    $("cancelar").onclick=()=>dialog.close();
    dialog.oninput=invalidar;
    async function carregar(file,aba=""){
        invalidar();
        const controle=seq;
        $("amostra").hidden=true;
        arquivo=file;
        const tipo=file.name?.split(".").pop().toLowerCase()||"tsv";
        try{
            const res=await post("/tabela/"+tipo+"?aba="+encodeURIComponent(aba),file);
            if(controle!==seq)return;
            tabela=res;
            $("aba").replaceChildren(...res.abas.map(a=>new Option(a,a,false,a===aba)));
            $("aba").parentElement.hidden=res.abas.length<2;
            $("titulos").checked=res.cabecalho;
            const n=Math.max(...res.linhas.map(([,l])=>l.length));
            const titulos=Array.from({length:n},(_,i)=>(i+1)+" · "+(res.linhas[0][1][i]||"").slice(0,40));
            $("mapa").replaceChildren();
            for(const [k,t] of Object.entries({descricao:"Descrição",quantidade:"Quantidade",unitario:"Preço unitário",ncm:"NCM",total:"Total (opcional)"})){
                const label=document.createElement("label"),select=document.createElement("select");
                label.textContent=t;select.name=k;select.add(new Option("Não usar",""));
                titulos.forEach((s,i)=>select.add(new Option(s,i,false,res.mapa[k]===i)));
                label.append(select);$("mapa").append(label);
            }
            $("exemplo").replaceChildren();
            for(const [num,l] of res.linhas.slice(0,8)){
                const tr=$("exemplo").insertRow();
                for(const v of ["#"+num,...l]) tr.insertCell().textContent=v;
            }
            $("amostra").hidden=false;
        }catch(e){resultado(e.message);}
    }
    $("arquivo").onchange=e=>{if(e.target.files[0]) carregar(e.target.files[0]);};
    $("aba").onchange=e=>carregar(arquivo,e.target.value);
    $("colar").addEventListener("input",e=>{e.stopPropagation();carregar(new Blob([e.target.value]));});
    document.addEventListener("paste",e=>{
        const t=e.clipboardData.getData("text/plain");
        if(!t.includes("\t")||document.querySelector("dialog[open]"))return;
        e.preventDefault();
        try{abrir();$("colar").value=t;carregar(new Blob([t]));}catch(ex){erro(ex.message);}
    });
    function dados(){
        const mapa={};
        for(const el of all("#mapa select")) mapa[el.name]=el.value===""?null:+el.value;
        return {tipo:editor.dataset.tipo,linhas:tabela.linhas,mapa,cabecalho:$("titulos").checked,modo:$("modo").value,versao};
    }
    $("revisar").onclick=async()=>{
        invalidar();const controle=seq;
        try{
            const r=await post("/revisar",dados());
            if(controle!==seq)return;
            resultado([r.quantidade+" itens válidos.",r.ignorados.length?"Rodapés ignorados: "+r.ignorados:"",
                ...r.erros].filter(Boolean).join("\n"));
            $("aplicar").disabled=!!r.erros.length;
        }catch(e){resultado(e.message);}
    };
    $("aplicar").onclick=async()=>{
        if(!confirm($("modo").value==="trocar"?"Substituir todos os itens?":"Acrescentar itens?"))return;
        $("aplicar").disabled=true;
        try{
            pronto();
            const d=await post(rota("importar"),{...dados(),confirmar:true});
            versao=d.versao;desenhar(d.itens);dialog.close();status("Salvo");
        }catch(e){resultado(e.message);}
    };
}
if($("ajustar")){
    const dialog=$("ajuste");
    const limpar=()=>{
        $("retorno").textContent="";$("proposta").hidden=true;$("revisado").checked=false;
    };
    acao($("ajustar"),()=>{pronto();limpar();dialog.showModal();});
    $("fecharAjuste").onclick=()=>dialog.close();
    $("alvo").oninput=limpar;
    let alvo;
    acao($("simular"),async()=>{
        limpar();alvo=$("alvo").value;
        try{
            const r=await post(rota("simular"),{versao,alvo});
            if($("alvo").value!==alvo)return;
            const aviso=$("retorno");
            aviso.textContent=r.original+" → "+r.alvo+" · "+r.aviso;
            for(const valor of r.alternativas){
                const b=document.createElement("button");
                b.textContent=moeda(valor);
                b.onclick=()=>{limpar();$("alvo").value=valor.replace(".",",");};
                aviso.append(b);
            }
            if(!r.precos.length)return;
            $("comparar").replaceChildren();
            lerItens().forEach((item,i)=>{
                const tr=$("comparar").insertRow();
                const cent=BigInt(r.precos[i].replace(".",""))*BigInt(item.quantidade);
                const s=String(cent).padStart(3,"0");
                for(const v of [item.descricao,item.quantidade,item.unitario,moeda(r.precos[i]),
                    $("itens").rows[i].querySelector(".subtotal").textContent,moeda(s.slice(0,-2)+"."+s.slice(-2))])
                    tr.insertCell().textContent=v;
            });
            $("proposta").hidden=false;
        }catch(e){$("retorno").textContent=e.message;}
    });
    async function ajustar(acao){
        pronto();
        editor.inert=true;
        try{
            const d=await post(rota(acao),{versao,alvo,revisado:$("revisado").checked,confirmar:true});
            versao=d.versao;desenhar(d.itens);dialog.close();status("Salvo");
        }finally{editor.inert=false;}
    }
    acao($("confirmarAjuste"),async()=>{
        try{await ajustar("ajustar");}catch(e){$("retorno").textContent=e.message;}
    });
    acao($("desfazer"),async()=>{
        if(confirm("Restaurar preços anteriores ao último ajuste?"))await ajustar("desfazer");
    });
    $("voltar").onclick=()=>$("checks").close();
    acao($("conferir"),async()=>{
        pronto();
        const res=await fetch("/conferir/"+editor.dataset.id);
        if(!res.ok)throw new Error("Não foi possível conferir.");
        const d=await res.json();
        pronto();
        if(versao!==d.versao)throw new Error("Outra aba alterou este documento. Recarregue.");
        for(const k of ["erros","avisos"]){
            $(k).textContent=d[k].length?"":"Nenhum.";
            for(const [url,msg] of d[k]){
                const a=document.createElement("a");
                a.href=url;a.textContent=msg;a.className="linha";
                a.onclick=()=>{$("checks").close();if(url.startsWith("#"))$(url.slice(1))?.focus();};
                $(k).append(a);
            }
        }
        const painel=$("semelhantes");
        painel.hidden=!d.alerta;
        $("previa").hidden=!!d.alerta;
        if(d.alerta){
            painel.textContent="Mesmo cliente, escola quando aplicável, produtos, quantidades e preços.";
            for(const x of d.similares){
                const p=document.createElement("p");
                p.textContent=(x.tipo==="NFE"?"Rascunho ":"NF-e ")+x.numero+" · "+x.data+" · "+moeda((BigInt(x.valor||0)/100n)+"."+String(x.valor||0).padStart(2,"0").slice(-2));
                painel.append(p);
            }
            const confirmar=document.createElement("button");
            confirmar.textContent="Confirmo que é uma venda distinta";
            confirmar.onclick=async()=>{
                confirmar.disabled=true;
                try{
                    pronto();
                    await post("/distinta/"+editor.dataset.id,{alerta:d.alerta,versao,confirmar:true});
                    painel.hidden=true;$("previa").hidden=false;
                }catch(e){painel.textContent=e.message;}
            };
            painel.append(confirmar);
        }
        $("previa").href="/previa/"+editor.dataset.id+"/"+d.chave;
        $("checks").showModal();
    });
}
