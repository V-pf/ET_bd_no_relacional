"""Errores de negocio independientes de los códigos HTTP."""


class NoEncontrado(Exception):
    pass


class Conflicto(Exception):
    pass


class DatosInvalidos(Exception):
    pass
