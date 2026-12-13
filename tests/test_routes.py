"""
Verifica que las rutas publicas no cambien de URL ni de vista, para que
reorganizar los archivos internos no sea un cambio que rompa al cliente.
"""
from django.urls import resolve

RUTAS_ESPERADAS = {
    "/register/": "RegisterView",
    "/login/": "CustomTokenObtainPairView",
    "/user/": "UserDetailView",
    "/user/update/": "UpdateUserView",
    "/user/delete/": "DeleteUserView",
    "/user/change-password/": "ChangePasswordView",
    "/emotions/simulate/": "EmotionSimulationView",
    "/emotions/analasis/": "ClusterSentimentAnalysisView",
    "/me/": "MeView",
    "/me/analsis": "AnalisisView",
}


def test_public_routes_resolve_to_expected_views():
    for ruta, nombre_vista in RUTAS_ESPERADAS.items():
        match = resolve(ruta)
        assert match.func.view_class.__name__ == nombre_vista, (
            f"{ruta} deberia resolver a {nombre_vista}, "
            f"resolvio a {match.func.view_class.__name__}"
        )
