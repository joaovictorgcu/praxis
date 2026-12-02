package school.cesar.praxis.infrastructure.persistence.adapter;

import org.springframework.stereotype.Repository;
import school.cesar.praxis.application.port.out.ModeloRepositorio;
import school.cesar.praxis.domain.modelo.CodigoModelo;
import school.cesar.praxis.domain.modelo.ModeloDocumento;
import school.cesar.praxis.infrastructure.persistence.mapper.DocumentoMapper;
import school.cesar.praxis.infrastructure.persistence.repository.ModeloJpaRepository;

import java.util.List;
import java.util.Optional;

/** Adaptador de saida: cadastro de modelos de peca em JPA. */
@Repository
public class ModeloRepositorioJpa implements ModeloRepositorio {

    private final ModeloJpaRepository jpa;

    public ModeloRepositorioJpa(ModeloJpaRepository jpa) {
        this.jpa = jpa;
    }

    @Override
    public ModeloDocumento salvar(ModeloDocumento modelo) {
        return DocumentoMapper.paraDominio(jpa.save(DocumentoMapper.paraEntidade(modelo)));
    }

    @Override
    public Optional<ModeloDocumento> porCodigo(CodigoModelo codigo) {
        return jpa.findByCodigo(codigo.valor()).map(DocumentoMapper::paraDominio);
    }

    @Override
    public Optional<ModeloDocumento> porId(Long id) {
        return jpa.findById(id).map(DocumentoMapper::paraDominio);
    }

    @Override
    public List<ModeloDocumento> listar() {
        return jpa.findAll().stream().map(DocumentoMapper::paraDominio).toList();
    }

    @Override
    public void remover(Long id) {
        jpa.deleteById(id);
    }
}
