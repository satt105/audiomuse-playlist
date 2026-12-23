"""Noms propres : retire « _automatic », « _instant » et les « _ » des playlists AudioMuse.

AudioMuse reconnaît ses anciennes playlists à leur suffixe « _automatic » et les
supprime avant chaque clustering. Une fois renommées, il ne les voit plus : ce
plugin retient donc celles qu'il a renommées et les supprime lui-même, seulement
quand un nouveau lot est arrivé. Toute playlist renommée à la main est conservée.
"""

import re
import time

from plugin.api import active_server_id, get_setting, logger, set_setting

TACHE = 'plugin.noms_propres.renommer'
HORAIRE = '30 3 * * *'
AGE_MINIMUM = 3600  # un lot renommé depuis moins d'une heure n'est jamais supprimé

SUFFIXE = re.compile(r'_(automatic|instant)((?:\s*\(\d+\))?)$', re.IGNORECASE)


def nom_propre(nom):
    """Renvoie (nouveau nom, type) ou None si la playlist ne vient pas d'AudioMuse."""
    trouve = SUFFIXE.search(nom or '')
    if not trouve:
        return None
    base = nom[:trouve.start()] + trouve.group(2)
    propre = re.sub(r'[\s_]+', ' ', base).strip()
    return (propre, trouve.group(1).lower()) if propre else None


def nom_libre(nom, pris):
    candidat, n = nom, 1
    while candidat.casefold() in pris:
        n += 1
        candidat = f'{nom} {n}'
    return candidat


def renommer():
    from tasks.mediaserver import navidrome

    cle = f"lot_{active_server_id() or 'defaut'}"
    suivies = dict(get_setting(cle, {}) or {})  # id -> {nom, date}
    playlists = navidrome.get_all_playlists()
    if not playlists:
        logger.warning('Noms propres : aucune playlist reçue de Navidrome, rien à faire')
        return {'message': 'Aucune playlist reçue de Navidrome.'}

    noms = {p['Id']: p.get('Name') or '' for p in playlists}
    # Supprimée ou renommée à la main : on ne la suit plus, donc on n'y touche plus.
    suivies = {i: s for i, s in suivies.items() if noms.get(i) == s['nom']}

    a_faire = [(i, nom, nom_propre(nom)) for i, nom in noms.items() if nom_propre(nom)]
    nouveau_lot = any(genre == 'automatic' for _, _, (_, genre) in a_faire)
    maintenant = time.time()
    perimees = [
        i for i, s in suivies.items()
        if nouveau_lot and maintenant - s['date'] >= AGE_MINIMUM
    ]

    pris = {nom.casefold() for i, nom in noms.items()
            if i not in perimees and not nom_propre(nom)}
    renommees = echecs = 0
    lot_renomme = False
    for ident, ancien, (propre, genre) in a_faire:
        nouveau = nom_libre(propre, pris)
        reponse = navidrome._navidrome_request(
            'updatePlaylist', {'playlistId': ident, 'name': nouveau}, method='post')
        if not (reponse and reponse.get('status') == 'ok'):
            echecs += 1
            logger.error("Noms propres : échec du renommage de '%s'", ancien)
            continue
        pris.add(nouveau.casefold())
        renommees += 1
        logger.info("Noms propres : '%s' -> '%s'", ancien, nouveau)
        if genre == 'automatic':
            lot_renomme = True
            suivies[ident] = {'nom': nouveau, 'date': maintenant}
            set_setting(cle, suivies)

    supprimees = 0
    if lot_renomme:
        for ident in perimees:
            if navidrome.delete_playlist(ident):
                supprimees += 1
                suivies.pop(ident, None)
            else:
                echecs += 1
    set_setting(cle, suivies)

    message = f'{renommees} renommée(s), {supprimees} ancienne(s) supprimée(s), {echecs} échec(s).'
    logger.info('Noms propres : %s', message)
    if echecs and not renommees:
        raise RuntimeError(message)
    return {'message': message}


def planifier(db):
    cur = db.cursor()
    cur.execute(
        'INSERT INTO cron (name, task_type, cron_expr, enabled) VALUES (%s, %s, %s, TRUE) '
        'ON CONFLICT (task_type) DO NOTHING',
        (TACHE, TACHE, HORAIRE),
    )
    db.commit()
    cur.close()


def register(ctx):
    ctx.add_cron_task('renommer', renommer)
    ctx.on_install(planifier)
