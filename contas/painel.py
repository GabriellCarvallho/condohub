

from contas.models import Papel, Usuario
from core.painel import Indicador


class ProvedorContas:
    def indicadores(self, usuario) -> list[Indicador]:
        if usuario.papel != Papel.SINDICO:
            return []
        total = Usuario.objects.filter(papel=Papel.MORADOR, is_active=True).count()
        return [Indicador(rotulo="Moradores cadastrados", valor=total)]