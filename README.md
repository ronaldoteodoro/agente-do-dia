# Agente do dia

Tarefas e rotinas pelo Telegram, compromissos da Google Agenda e, às 7h, o resumo do dia na impressora térmica.

## 1. Impressora no Proxmox

Ligue a impressora por USB em um nó e, no shell desse nó, confira:

    ls -l /dev/usb/lp0

Se não aparecer, rode `modprobe usblp` e olhe de novo.

Crie um container Debian (1 núcleo, 512 MB e 4 GB bastam) no mesmo nó e passe a impressora para ele, trocando 120 pelo número do container:

    pct set 120 --dev0 /dev/usb/lp0,mode=0666
    pct reboot 120

A opção `--dev0` precisa de Proxmox 8.2 ou mais novo. O container tem de ficar no nó da impressora, então não o deixe migrar pelo HA. Deixe a impressora ligada quando o container iniciar.

## 2. Instalar

Copie esta pasta para o container e rode como root:

    bash instalar.sh

## 3. Configurar

Edite `/opt/agente-do-dia/config.env`:

- **Telegram:** crie um bot com o @BotFather e cole o token.
- **Claude:** cole uma chave de API.
- **Google Agenda:** no computador, abra as configurações da agenda, procure "Integrar agenda" e copie o "Endereço secreto no formato iCal". Quem tiver esse endereço lê sua agenda, então trate-o como senha.
- **Impressora:** `IMPRESSORA_TIPO=escpos` para impressora de cupom (Goldensky GS-JP58H) ou `tspl` para etiqueta (AYIN AE240-BT).
- **Papel:** bobina contínua de 58 ou 80 mm, em `PAPEL_MM`. Na de etiqueta, `MARGEM_MM` corrige o deslocamento e `DENSIDADE`, o contraste.

Reinicie, mande "oi" ao bot e copie o número que ele responder para `TELEGRAM_CHAT_ID`. Reinicie de novo. Depois disso, o bot ignora qualquer outra pessoa.

    systemctl restart agente-do-dia

## Trello (opcional)

Preencha as opções `TRELLO_` e confira com `agente trello`. O agente sincroniza a cada minuto, mais ou menos:

- tarefa criada no Telegram vira cartão na lista de novas; cartão criado nessa lista vira tarefa;
- concluir de um lado conclui do outro, e o cartão vai para a lista de feitas;
- título e data mudados no Trello valem aqui;
- remover no Telegram arquiva o cartão, sem excluir;
- cada rotina tem um cartão fixo, marcado com 🔁, que reabre na lista de novas em cada dia previsto.

Depois da impressão automática das 7h, as tarefas do dia, as atrasadas e as rotinas vão de "A fazer" para "Fazer Hoje". Reimprimir não move nada; `/planejar` move na hora, sem imprimir.

## 4. Testar

    agente previa      # mostra o cupom na tela
    agente imprimir    # imprime agora
    agente teste       # moldura para conferir largura e margem
    agente status      # mostra se a impressora acusa erro
    journalctl -u agente-do-dia -f

## Se algo falhar

- **Impressora fora do ar às 7h:** o resumo vai para o Telegram e a impressão é tentada a cada 5 minutos até 12h.
- **Acabou o papel:** algumas impressoras aceitam os dados mesmo assim. Troque o papel e mande /imprimir.
- **API do Claude fora do ar:** o cupom sai sem a frase de abertura; use /add para criar tarefas.
- **Google fora do ar:** usa a última cópia da agenda e avisa no cupom.

Backup: copie `/var/lib/agente-do-dia/agente.db`.

## Testes

Rodam com serviços simulados, sem impressora nem chaves:

    python testes/teste_agente.py
    IMPRESSORA_TIPO=tspl PAPEL_MM=80 python testes/teste_agente.py
    python testes/teste_trello.py

O histórico está em `VERSOES.md`.
