"use strict";
function mensagem(dialog, msg){
    dialog.querySelector("[role=alert]").textContent=msg;
}
function blocos(elemento, partes){
    elemento.replaceChildren();
    for(const texto of partes){
        const p=document.createElement("p");
        p.textContent=texto;elemento.append(p);
    }
}
function preencherTabela(tbody,itens,chaves){
    tbody.replaceChildren();
    for(const item of itens){
        const tr=tbody.insertRow();
        for(const k of chaves) tr.insertCell().textContent=item[k]??"";
    }
}
async function obter(url){
    const resp=await fetch(url);
    const dados=await resp.json();
    if(!resp.ok)throw new Error(dados.detail||"Falha na consulta.");
    return dados;
}
all("[data-fechar]").forEach(b=>b.onclick=()=>b.closest("dialog").close());
all("[data-entrada]").forEach(b=>acao(b,async()=>{
    const d=await post("/novo",{tipo:"ORC_VENDA"});
    location.href="/?id="+d.id+"#"+b.dataset.entrada;
}));
if($("notas")){
    const dialog=$("notas");
    let seq=0;
    function iniciarNota(){
        $("revisaoNota").hidden=true;mensagem(dialog,"");
        return ++seq;
    }
    async function listarNotas(){
        const ordem=iniciarNota();
        $("arquivoXML").value="";
        $("notaLocal").replaceChildren(new Option("Carregando…",""));
        dialog.showModal();
        try{
            const notas=await obter("/notas");
            if(ordem!==seq)return;
            $("notaLocal").replaceChildren(new Option(notas.length?"Escolha uma nota":"Nenhuma nota importada. Abra um XML acima.",""));
            for(const n of notas){
                const titulo=[n.numero+" / "+n.serie,n.data,n.escola,n.designacao,moeda(n.total)].filter(Boolean).join(" · ");
                $("notaLocal").add(new Option(titulo,n.id));
            }
        }catch(e){mensagem(dialog,e.message);}
    }
    $("acervo").onclick=listarNotas;
    $("xml").onclick=listarNotas;
    async function analisar(id,ordem){
        if(!id)return;
        const d=await obter("/notas/"+id);
        if(ordem!==seq)return;
        const n=d.nota;
        blocos($("partes"),[
            "NF-e "+n.numero+" · Série "+n.serie+" · "+n.data+" · Total declarado "+moeda(n.total),
            "Destinatário do XML · "+n.destinatario+" · "+n.endereco_fiscal,
            "Cliente local · "+d.cliente,
            "Escola do XML · "+n.escola+" "+n.designacao+" · "+n.endereco_escolar,
            "Escola local · "+d.escola
        ]);
        preencherTabela($("originais"),n.itens,["codigo","descricao","unidade","ncm","quantidade","unitario","subtotal"]);
        blocos($("avisosNota"),[...d.avisos,"A cópia será editável. Nenhum cadastro será criado ou alterado."]);
        $("usarNota").dataset.id=id;
        $("revisaoNota").hidden=false;
    }
    $("notaLocal").onchange=async e=>{
        try{await analisar(e.target.value,iniciarNota());}catch(ex){mensagem(dialog,ex.message);}
    };
    $("arquivoXML").onchange=async e=>{
        const file=e.target.files[0];
        if(!file)return;
        const ordem=iniciarNota();
        try{
            const previa=await post("/acervo/xml",file);
            if(previa.tipo!=="venda"||previa.conflito)throw new Error("Confira o tipo e a identidade no Histórico.");
            if(!confirm("Importar NF-e "+previa.numero+" · "+previa.estado+"?"))return;
            const r=await post("/notas/importar?preservar="+$("guardarNfe").checked,file);
            if(ordem!==seq)return;
            if(!Array.from($("notaLocal").options).some(x=>x.value===String(r.id)))
                $("notaLocal").add(new Option("NF-e importada · ID "+r.id,r.id));
            $("notaLocal").value=r.id;
            await analisar(r.id,ordem);
        }catch(ex){mensagem(dialog,ex.message);}
    };
    acao($("usarNota"),async()=>{
        try{
            const r=await post("/notas/"+$("usarNota").dataset.id+"/orcamento",{confirmar:true});
            location.href="/?id="+r.id;
        }catch(ex){mensagem(dialog,ex.message);}
    });
}
if($("exportar")){
    if($("importar")&&["#planilha","#colar"].includes(location.hash)){
        const colar=location.hash==="#colar";
        history.replaceState(null,"",location.pathname+location.search);
        $("importar").click();
        if(colar)$("colar").focus();
    }
    const revisao=$("revisao"),versoes=$("versoes");
    const base="/orcamentos/"+editor.dataset.id+"/";
    let proposta;
    async function aguardar(){
        if(pendente && !gravando && !$("status").classList.contains("falha"))await salvar();
        while(gravando)await new Promise(resolve=>setTimeout(resolve,50));
        pronto();
    }
    if($("paraVenda"))acao($("paraVenda"),async()=>{
        await aguardar();
        if(!confirm("Criar uma venda independente para revisão fiscal? Nenhuma nota será emitida."))return;
        const d=await post(rota("venda"),{versao,confirmar:true});
        location.href="/?id="+d.id;
    });
    function invalidar(){
        proposta=null;$("aprovado").checked=false;habilitar();
    }
    async function revisar(avulso){
        invalidar();mensagem(revisao,"");
        const dados={versao,avulso};
        const r=await post(base+"revisao",dados);
        pronto();
        if(versao!==dados.versao)throw new Error("O orçamento mudou. Confira novamente.");
        $("dataOrc").textContent="Data do orçamento · "+r.data+" · Validade de 15 dias";
        $("avulso").hidden=!r.avulso;
        $("nomeOrc").value=r.nome;$("ruaOrc").value=r.endereco;
        $("destinoOrc").textContent=[r.nome,r.endereco].filter(Boolean).join(" · ")||"Informe o nome e o endereço acima.";
        preencherTabela($("linhasOrc"),r.itens,["codigo","descricao","quantidade","preco","subtotal"]);
        if($("resumoServico"))$("resumoServico").textContent=[r.descricao,r.observacoes].filter(Boolean).join("\n\n");
        $("somaOrc").textContent="Total "+r.total;
        blocos($("ressalvas"),r.avisos);
        if(r.nome&&r.endereco)proposta={...dados,assinatura:r.assinatura,confirmar:true};
        if(!revisao.open)revisao.showModal();
    }
    $("avulso").oninput=invalidar;
    function habilitar(){
        $("gerar").disabled=$("csvOrc").disabled=!proposta||!$("aprovado").checked;
    }
    $("aprovado").onchange=()=>{
        habilitar();
        mensagem(revisao,proposta?"":"Confira primeiro os dados avulsos.");
    };
    acao($("exportar"),async()=>{await aguardar();await revisar(null);});
    acao($("atualizarOrc"),async()=>{
        try{await revisar({nome:$("nomeOrc").value,endereco:$("ruaOrc").value});}
        catch(e){mensagem(revisao,e.message);}
    });
    $("historico").onclick=()=>versoes.showModal();
    const statusLote=(dialog,texto)=>dialog.querySelector("[role=status]").textContent=texto;
    async function atualizar(id, avisos=[]){
        const pagina=await fetch(location.href);
        if(!pagina.ok)throw new Error("Reabra as versões para conferir a geração.");
        const doc=new DOMParser().parseFromString(await pagina.text(),"text/html");
        $("arquivos").replaceChildren(...doc.querySelector("#arquivos").childNodes);
        $("historico").textContent=doc.querySelector("#historico").textContent;
        mensagem(versoes,avisos.join(" · "));
        statusLote(versoes,"Lote "+id+" atualizado.");
        revisao.close();
        if(!versoes.open)versoes.showModal();
        const lote=$("arquivos").querySelector('[data-lote="'+id+'"]');
        if(lote)$("arquivos").prepend(lote);
        versoes.scrollTop=0;
    }
    async function gerar(dialog,id,modelos){
        const avisos=[];
        for(const [i,layout] of modelos.entries()){
            const nome=layout==="classico"?"JCX":"Histórico · "+layout;
            statusLote(dialog,(i+1)+" de "+modelos.length+" · "+nome+" · Gerando arquivos…");
            try{
                const r=await post("/lotes/"+id+"/gerar/"+layout,{});
                if(!r.pdf)avisos.push(nome+" · "+r.aviso);
            }catch(e){avisos.push(nome+" · "+e.message);}
        }
        await atualizar(id,avisos);
    }
    async function iniciar(csv){
        if(revisao.inert||!proposta||!$("aprovado").checked)return;
        revisao.inert=true;
        try{
            pronto();
            if(csv)return await baixar(base+($("servico")?"txt":"csv"),proposta);
            const modelos=["classico"];
            const lote=await post(base+"lotes",{...proposta,modelos});
            await gerar(revisao,lote.id,modelos);
        }catch(e){mensagem(revisao,e.message);}
        finally{revisao.inert=false;statusLote(revisao,"");}
    }
    $("gerar").onclick=()=>iniciar(false);
    $("csvOrc").onclick=()=>iniciar(true);
    for(const dialog of [revisao,versoes])dialog.oncancel=e=>{if(dialog.inert)e.preventDefault();};
    async function baixar(url,dados){
        const res=await fetch(url,{method:"POST",body:JSON.stringify(dados),
            headers:{"Content-Type":"application/json","X-CSRF":document.querySelector("[name=csrf]").content}});
        if(!res.ok)throw new Error((await res.json()).detail);
        const a=document.createElement("a");
        const header=res.headers.get("Content-Disposition");
        a.download=header.includes("filename*=")?decodeURIComponent(header.split("''")[1]):header.split('"')[1];
        a.href=URL.createObjectURL(await res.blob());
        a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    }
    $("arquivos").onclick=async e=>{
        const btn=e.target.closest("button");
        if(!btn||versoes.inert)return;
        const lote=btn.closest("[data-lote]");
        const id=lote.dataset.lote;
        const url="/lotes/"+id+"/";
        versoes.inert=true;mensagem(versoes,"");
        try{
            if(btn.hasAttribute("data-repetir")){
                const falhas=[...lote.querySelectorAll("[data-retomar]")];
                await gerar(versoes,id,falhas.map(x=>x.closest("[data-layout]").dataset.layout));
            }else if(btn.hasAttribute("data-anexar")){
                const arquivo=btn.closest("details").querySelector("[type=file]").files[0];
                if(!arquivo)throw new Error("Escolha uma proposta original.");
                const marcados=[...lote.querySelectorAll("[data-original]:checked")].map(x=>x.value);
                await post(url+"anexos?nome="+encodeURIComponent(arquivo.name),arquivo);
                await atualizar(id);
                for(const input of all("#arquivos [data-original]"))
                    if(marcados.includes(input.value))input.checked=true;
            }else if(btn.hasAttribute("data-baixar-original")){
                await baixar(url+"anexos/"+btn.dataset.baixarOriginal+"/baixar",{});
            }else if(btn.hasAttribute("data-zip")){
                await baixar(url+"zip",{formato:lote.querySelector("select").value,
                    parcial:!!lote.querySelector("[data-falta]"),
                    jcx:!!lote.querySelector("[data-jcx]:checked"),
                    anexos:[...lote.querySelectorAll("[data-original]:checked")].map(x=>+x.value)});
            }else{
                const numero=btn.closest("[data-versao]").dataset.versao;
                await baixar("/versoes/"+numero+"/baixar/"+btn.dataset.arquivo,{});
            }
        }catch(ex){mensagem(versoes,ex.message);}
        finally{versoes.inert=false;}
    };
}
if($("leituraServico")){
    const modal=$("leituraServico"), usar=$("usarNfse"), arquivo=$("arquivoNfse");
    let origem,sequencia=0;
    function limpar(){
        sequencia++;usar.disabled=true;origem=null;
        $("previaNfse").textContent="";mensagem(modal,"");
    }
    function previa(n,ref){
        origem=ref;
        const parte=p=>[p.nome,p.documento,p.endereco].filter(Boolean).join(" · ");
        $("previaNfse").textContent=[
            "NFS-e "+n.numero+" · "+n.identificador,
            "Prestador · "+parte(n.prestador),"Tomador · "+parte(n.tomador),
            "Emissão da nota · "+(n.emissao||"não informada"),
            "Processamento · "+(n.processamento||"—"),"Emissão da DPS · "+(n.emissao_dps||"—"),
            "Competência · "+(n.competencia||"—"),
            "Designação · "+(n.designacao||"a conferir"),
            "Valor sugerido (vServ) · "+(n.valor===null?"a informar":moeda(n.vServ)),
            ...Object.entries(n.valores).map(([k,v])=>k+" · "+v),
            n.descricao,...n.avisos].join("\n");
        usar.disabled=false;
    }
    function abrir(){
        limpar();arquivo.value="";$("listaNfse").replaceChildren();modal.showModal();
    }
    $("abrirNfse").onclick=abrir;
    $("buscarNfse").onclick=async()=>{
        abrir();
        const seq=sequencia;
        try{
            const lista=await obter("/nfse");
            if(seq!==sequencia)return;
            if(!lista.length)$("listaNfse").textContent="Nenhuma NFS-e importada. Escolha um XML acima.";
            for(const x of lista){
                const b=document.createElement("button");
                b.textContent=[x.nota.numero,x.nota.prestador.nome,x.nota.tomador.nome,x.nota.competencia].join(" · ");
                b.onclick=()=>{limpar();arquivo.value="";previa(x.nota,x.id);};
                $("listaNfse").append(b);
            }
        }catch(e){mensagem(modal,e.message);}
    };
    arquivo.onchange=async()=>{
        limpar();
        const file=arquivo.files[0],seq=sequencia;
        if(!file)return;
        try{
            const n=await post("/nfse/previa",file);
            if(seq===sequencia)previa(n,file);
        }catch(e){if(seq===sequencia)mensagem(modal,e.message);}
    };
    usar.onclick=async()=>{
        if(!origem||usar.disabled)return;
        usar.disabled=true;
        try{
            const d=origem instanceof File?await post("/nfse/importar?confirmar=true&preservar="+$("guardarNfse").checked,origem):
                await post("/nfse/"+origem+"/orcamento",{confirmar:true});
            location.href="/?id="+d.id;
        }catch(e){mensagem(modal,e.message);usar.disabled=false;}
    };
}
