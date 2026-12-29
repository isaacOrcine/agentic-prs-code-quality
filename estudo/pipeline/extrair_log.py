"""Extrai o log.txt que a atribuição (notebook 02) lê.

Formato (o mesmo do roteiro, passo 3.2): um registro por commit do first-parent, do mais novo ao
mais antigo, aberto por \\x1e, com seis campos separados por \\x1f:

    %H  hash do commit            %an  nome do autor
    %P  hashes dos pais           %ae  e-mail do autor
    %cI data do commit (ISO 8601) %B   mensagem completa (último campo; pode ter várias linhas)

Comando: git log --first-parent --format='%x1e%H%x1f%P%x1f%an%x1f%ae%x1f%cI%x1f%B' <head>
<head> é o último commit do first-parent até a data de coleta, gravado em head.txt.
"""
from comum import COLETA, data_git, git, pasta, repo_para_historico

FORMATO = '%x1e%H%x1f%P%x1f%an%x1f%ae%x1f%cI%x1f%B'


def executar(nome):
    repo = repo_para_historico(nome)
    sha = git(repo, 'rev-list', '-1', '--first-parent', f'--before={data_git(COLETA)}', 'HEAD').decode().strip()
    if not sha:
        raise RuntimeError('nenhum commit até a data de coleta')
    p = pasta(nome)
    (p / 'log.txt').write_bytes(git(repo, 'log', '--first-parent', f'--format={FORMATO}', sha))
    (p / 'head.txt').write_text(sha + '\n')
