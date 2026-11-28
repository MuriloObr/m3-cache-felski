"""Ferramentas de analise: consulta por numero, mapa de conjuntos e tabelas.

Autores:
  - Murilo Dressel Obregão
  - Pedro L. Pereira
  - Paulo Torres
"""

import hashlib
import subprocess
import sys
import unittest

from tests.apoio import RAIZ

import tabelas

RESULTADOS = RAIZ / "resultados" / "experimentos"


def rodar(script, *argumentos):
    return subprocess.run(
        [sys.executable, str(RAIZ / script), *map(str, argumentos)],
        capture_output=True,
        text=True,
        cwd=RAIZ,
    )


def impressao_digital():
    """Hash de todas as saidas brutas e resumos, para provar que nada mudou."""
    soma = hashlib.sha256()
    for arquivo in sorted(RESULTADOS.rglob("*")):
        if arquivo.is_file():
            soma.update(str(arquivo.relative_to(RAIZ)).encode())
            soma.update(arquivo.read_bytes())
    return soma.hexdigest()


class TesteConsultaPorNumero(unittest.TestCase):
    def test_imprime_so_os_acessos_pedidos_com_cabecalho(self):
        resultado = rodar("consultar_acessos.py", "E2_bloco_16", "2", "9")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = resultado.stdout.splitlines()
        self.assertEqual(
            linhas[0], "# resultados/experimentos/E2_bloco_16/saida.txt"
        )
        self.assertTrue(linhas[1].startswith("CONFIGURACAO"))
        self.assertTrue(linhas[2].startswith("CAMPOS"))
        acessos = [linha for linha in linhas if " R 0x" in linha]
        self.assertEqual(len(acessos), 2)
        self.assertRegex(acessos[0], r"^\s+2\s+R 0x10000048 .*idx=4\b")
        self.assertRegex(acessos[1], r"^\s+9\s+R 0x10000240 .*expulsa 0x10000040")
        self.assertIn("   ...", linhas)

    def test_linhas_sao_copiadas_sem_alteracao_da_saida_bruta(self):
        bruta = (RESULTADOS / "E6_copia_WB" / "saida.txt").read_text(
            encoding="utf-8"
        ).splitlines()
        resultado = rodar("consultar_acessos.py", "E6_copia_WB", "65-66")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        for linha in resultado.stdout.splitlines()[4:]:
            self.assertIn(linha, bruta)
        self.assertIn("(writeback)", resultado.stdout)
        self.assertNotIn("...", resultado.stdout)

    def test_intervalos_e_virgulas_sao_ordenados_sem_repeticao(self):
        resultado = rodar(
            "consultar_acessos.py", "E1_bloco_16", "4,2", "1-3"
        )

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        numeros = [
            int(linha.split()[0]) for linha in resultado.stdout.splitlines()
            if " R 0x" in linha
        ]
        self.assertEqual(numeros, [1, 2, 3, 4])

    def test_resumo_opcional(self):
        resultado = rodar("consultar_acessos.py", "E2_bloco_16", "--resumo")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("taxa de acerto ...... 37.50%", resultado.stdout)

    def test_acesso_fora_da_saida_falha(self):
        resultado = rodar("consultar_acessos.py", "E2_bloco_16", "65")

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("65", resultado.stderr)
        self.assertEqual(resultado.stdout, "")

    def test_caso_inexistente_falha_e_lista_os_disponiveis(self):
        resultado = rodar("consultar_acessos.py", "E9_nada", "1")

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("E2_bloco_16", resultado.stderr)

    def test_nao_altera_resultados(self):
        antes = impressao_digital()
        rodar("consultar_acessos.py", "E5_laco_80_vias_01", "81-84", "--resumo")
        self.assertEqual(impressao_digital(), antes)


class TesteMapaDeConjuntos(unittest.TestCase):
    def test_e2_bloco_16_mostra_os_quatro_pares_de_registros(self):
        resultado = rodar(
            "mapa_conjuntos.py", "--caso", "E2_bloco_16", "--disputados"
        )

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        saida = resultado.stdout
        for indice in (4, 6, 13, 15):
            self.assertIn(f"conjunto {indice}  (2 blocos > 1 via)", saida)
        self.assertNotIn("conjunto 0 ", saida)
        self.assertIn(
            "  bloco 0x10000040  enderecos 0x10000048  acessos 2, 18, 34, 50",
            saida,
        )
        self.assertIn(
            "  bloco 0x10000240  enderecos 0x10000240  acessos 9, 25, 41, 57",
            saida,
        )
        self.assertIn("com mais blocos que vias: 4, 6, 13, 15", saida)

    def test_desafio_com_4_vias_cabe_no_conjunto_0(self):
        resultado = rodar("mapa_conjuntos.py", "--caso", "DESAFIO_vias_04")

        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("conjunto 0  (4 blocos, 4 vias)", resultado.stdout)
        self.assertIn("com mais blocos que vias: nenhum", resultado.stdout)
        self.assertIn("conjuntos vazios: 1, 2, 3", resultado.stdout)

    def test_parametros_explicitos_equivalem_ao_caso(self):
        por_caso = rodar("mapa_conjuntos.py", "--caso", "E5_laco_80_vias_02")
        explicito = rodar(
            "mapa_conjuntos.py",
            "--traco", "docs/experimentos/E5_laco_80.txt",
            "--capacidade", 256, "--bloco", 16, "--vias", 2,
        )

        self.assertEqual(por_caso.returncode, 0, por_caso.stderr)
        self.assertEqual(por_caso.stdout, explicito.stdout)
        self.assertIn("acessos 1-4, 81-84, 161-164", por_caso.stdout)

    def test_saida_deterministica(self):
        primeira = rodar("mapa_conjuntos.py", "--caso", "E3_vias_01")
        segunda = rodar("mapa_conjuntos.py", "--caso", "E3_vias_01")

        self.assertEqual(primeira.returncode, 0, primeira.stderr)
        self.assertEqual(primeira.stdout, segunda.stdout)

    def test_configuracao_impossivel_falha(self):
        resultado = rodar(
            "mapa_conjuntos.py",
            "--traco", "docs/experimentos/E1_varredura.txt",
            "--capacidade", 256, "--bloco", 16, "--vias", 32,
        )

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("vias", resultado.stderr)

    def test_argumentos_incompletos_falham(self):
        resultado = rodar("mapa_conjuntos.py", "--capacidade", 256)

        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("--caso", resultado.stderr)


class TesteGeradorDeTabelas(unittest.TestCase):
    def setUp(self):
        self.dados = tabelas.carregar_resumos()

    def test_e2_tem_coluna_derivada_de_bytes_por_byte_usado(self):
        tabela = tabelas.tabela_blocos(self.dados, "E2", derivada=True)
        linhas = tabela.splitlines()

        self.assertTrue(linhas[0].endswith("| Bytes lidos por byte usado |"))
        razoes = [linha.split("|")[-2].strip() for linha in linhas[2:]]
        self.assertEqual(razoes, ["0,25", "0,50", "2,50", "8,00", "16,00"])

    def test_razao_vem_dos_json(self):
        for bloco in (4, 8, 16, 32, 64):
            item = self.dados[f"E2_bloco_{bloco:02d}"]
            self.assertEqual(tabelas.bytes_usados(item), 256)
            self.assertEqual(
                tabelas.razao_trazidos_por_usado(item),
                item["bytes_lidos"] / 256,
            )

    def test_e1_mantem_as_colunas_do_enunciado(self):
        cabecalho = tabelas.tabela_blocos(self.dados, "E1").splitlines()[0]

        self.assertEqual(
            cabecalho,
            "| Bloco (B) | Acertos | Taxa de acerto | Compuls. | Conflito "
            "| Capac. | Bytes lidos |",
        )

    def test_tabelas_versionadas_batem_com_a_geracao(self):
        gerado = tabelas.montar_tabelas(self.dados) + "\n"
        versionado = (RAIZ / "resultados" / "tabelas" / "tabelas.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(gerado, versionado)

    def test_geracao_e_deterministica_e_nao_altera_resultados(self):
        antes = impressao_digital()
        primeira = tabelas.montar_tabelas(tabelas.carregar_resumos())
        segunda = tabelas.montar_tabelas(tabelas.carregar_resumos())

        self.assertEqual(primeira, segunda)
        self.assertEqual(impressao_digital(), antes)


if __name__ == "__main__":
    unittest.main()
