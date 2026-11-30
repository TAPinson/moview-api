from __future__ import annotations

from pathlib import Path
from typing import Any

from graphql import GraphQLResolveInfo, build_schema

from moview_api.movie_night import list_movie_nights, respond_to_movie_night
from moview_api.comments import add_comment, delete_comment, list_comments
from moview_api.db import (
    get_movie_user_state,
    accept_friend_request,
    cancel_friend_request,
    decline_friend_request,
    get_friends,
    get_incoming_friend_requests,
    get_outgoing_friend_requests,
    get_shared_watchlist,
    remove_friend,
    search_users_for_friends,
    send_friend_request,
    add_movie_like,
    get_movie_likes,
    get_movie_list_page,
    remove_movie_like,
    add_to_watchlist,
    get_or_create_user_profile,
    get_watchlist,
    get_watchlist_entries,
    mark_movie_watched,
    remove_from_watchlist,
    update_user_profile,
)
from moview_api.profile_photos import create_profile_photo_upload, profile_photo_url
from moview_api.invitation_service import schedule_movie_invitation
from moview_api.movie_details import enrich_movies
from moview_api.tmdb import discover_movies_by_genre, search_movies, search_people


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schema.graphql"


def resolve_health(_source: Any, _info: GraphQLResolveInfo) -> dict[str, Any]:
    return {"ok": True, "service": "moview-api"}


def resolve_users(_source: Any, _info: GraphQLResolveInfo) -> dict[str, Any]:
    return {}


def resolve_movies(_source: Any, _info: GraphQLResolveInfo) -> dict[str, Any]:
    return {}


def resolve_movie_search(
    _source: Any,
    _info: GraphQLResolveInfo,
    query: str,
) -> list[dict[str, Any]]:
    return search_movies(query)


def resolve_movies_by_genre(
    _source: Any, _info: GraphQLResolveInfo,
    genreId: int | None = None, page: int = 1,
    includeAdult: bool = False, personId: int | None = None,
    certification: str | None = None,
) -> dict[str, Any]:
    return discover_movies_by_genre(genreId, page, includeAdult, personId, certification)


def resolve_movie_people(
    _source: Any, _info: GraphQLResolveInfo, query: str,
    includeAdult: bool = False,
) -> list[dict[str, Any]]:
    return search_people(query, includeAdult)


def resolve_user_search(_source: Any, info: GraphQLResolveInfo, query: str) -> list[dict[str, Any]]:
    return build_user_search_response(_identity_claims(info.context or {}), query)


def resolve_friends(_source: Any, info: GraphQLResolveInfo) -> list[dict[str, Any]]:
    return build_friends_response(_identity_claims(info.context or {}))


def resolve_incoming_friend_requests(_source: Any, info: GraphQLResolveInfo) -> list[dict[str, Any]]:
    return build_incoming_friend_requests_response(_identity_claims(info.context or {}))


def resolve_outgoing_friend_requests(_source: Any, info: GraphQLResolveInfo) -> list[dict[str, Any]]:
    return build_outgoing_friend_requests_response(_identity_claims(info.context or {}))


def resolve_profile(_source: Any, info: GraphQLResolveInfo) -> dict[str, Any]:
    claims = _identity_claims(info.context or {})
    return build_user_profile_response(claims)


def resolve_watchlist(
    _source: Any,
    info: GraphQLResolveInfo,
    status: str | None = None,
) -> list[dict[str, Any]]:
    claims = _identity_claims(info.context or {})
    return build_watchlist_response(claims, status)


def resolve_shared_watchlist(
    _source: Any,
    info: GraphQLResolveInfo,
    friendUserId: int,
) -> list[dict[str, Any]]:
    return build_shared_watchlist_response(
        _identity_claims(info.context or {}),
        friendUserId,
    )


def resolve_watchlist_entries(
    _source: Any,
    info: GraphQLResolveInfo,
) -> list[dict[str, Any]]:
    claims = _identity_claims(info.context or {})
    return build_watchlist_entries_response(claims)


def resolve_likes_page(
    _source: Any,
    info: GraphQLResolveInfo,
    before: Any = None,
) -> dict[str, Any]:
    return build_movie_list_page(_identity_claims(info.context or {}), before)


def resolve_watchlist_page(
    _source: Any,
    info: GraphQLResolveInfo,
    status: str,
    before: Any = None,
) -> dict[str, Any]:
    return build_movie_list_page(_identity_claims(info.context or {}), before, status)


def resolve_likes(
    _source: Any,
    info: GraphQLResolveInfo,
    includeMovie: bool = True,
) -> list[dict[str, Any]]:
    claims = _identity_claims(info.context or {})
    return build_likes_response(claims, include_movie=includeMovie)


def resolve_update_user(
    _source: Any,
    info: GraphQLResolveInfo,
    input: dict[str, Any],
) -> dict[str, Any]:
    claims = _identity_claims(info.context or {})
    return build_update_user_response(claims, input)


def resolve_create_profile_photo_upload(
    _source: Any, info: GraphQLResolveInfo, contentType: str
) -> dict[str, Any]:
    return build_create_profile_photo_upload_response(
        _identity_claims(info.context or {}), contentType
    )


from .movie_night import list_movie_nights, respond_to_movie_night


def movie_night_user_id(claims: dict[str, Any]) -> int:
    user_uuid, email = _required_identity(claims)
    return get_or_create_user_profile(user_uuid=user_uuid, email=email)["id"]


def resolve_movie_night_invitations(_source: Any, info: GraphQLResolveInfo):
    return list_movie_nights(movie_night_user_id(_identity_claims(info.context or {})))


def resolve_respond_to_movie_night(
    _source: Any, info: GraphQLResolveInfo, id: int, decision: str
):
    return respond_to_movie_night(
        movie_night_user_id(_identity_claims(info.context or {})), id, decision
    )


def resolve_send_movie_invitation(
    _source: Any,
    info: GraphQLResolveInfo,
    input: dict[str, Any],
) -> dict[str, Any]:
    return build_send_movie_invitation_response(
        _identity_claims(info.context or {}),
        input,
    )


def build_send_movie_invitation_response(
    claims: dict[str, Any],
    input: dict[str, Any],
) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    if not isinstance(input, dict):
        raise RuntimeError("Movie invitation input is required.")
    return schedule_movie_invitation(
        user_uuid=user_uuid,
        email=email,
        input=input,
    )


def resolve_add_like(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
) -> dict[str, Any]:
    claims = _identity_claims(info.context or {})
    return build_add_like_response(claims, movieId)


def resolve_remove_like(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
) -> bool:
    claims = _identity_claims(info.context or {})
    return build_remove_like_response(claims, movieId)


def resolve_add_to_watchlist(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
) -> dict[str, Any]:
    claims = _identity_claims(info.context or {})
    return build_add_to_watchlist_response(claims, movieId)


def resolve_mark_watched(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
) -> dict[str, Any]:
    claims = _identity_claims(info.context or {})
    return build_mark_watched_response(claims, movieId)


def resolve_remove_from_watchlist(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
) -> bool:
    claims = _identity_claims(info.context or {})
    return build_remove_from_watchlist_response(claims, movieId)


def build_user_search_response(claims: dict[str, Any], query: str) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    users = search_users_for_friends(user_uuid=user_uuid, email=email, query=query)
    return [_with_profile_photo(user) for user in users]


def build_friends_response(claims: dict[str, Any]) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    relationships = get_friends(user_uuid=user_uuid, email=email)
    return [_with_friend_profile_photo(item) for item in relationships]


def build_incoming_friend_requests_response(claims: dict[str, Any]) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    relationships = get_incoming_friend_requests(user_uuid=user_uuid, email=email)
    return [_with_friend_profile_photo(item) for item in relationships]


def build_outgoing_friend_requests_response(claims: dict[str, Any]) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    relationships = get_outgoing_friend_requests(user_uuid=user_uuid, email=email)
    return [_with_friend_profile_photo(item) for item in relationships]


def build_send_friend_request_response(claims: dict[str, Any], user_id: int) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    relationship = send_friend_request(
        user_uuid=user_uuid, email=email, target_user_id=user_id
    )
    return _with_friend_profile_photo(relationship)


def build_accept_friend_request_response(claims: dict[str, Any], user_id: int) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    relationship = accept_friend_request(
        user_uuid=user_uuid, email=email, requester_user_id=user_id
    )
    return _with_friend_profile_photo(relationship)


def build_decline_friend_request_response(claims: dict[str, Any], user_id: int) -> bool:
    user_uuid, email = _required_identity(claims)
    return decline_friend_request(user_uuid=user_uuid, email=email, requester_user_id=user_id)


def build_cancel_friend_request_response(claims: dict[str, Any], user_id: int) -> bool:
    user_uuid, email = _required_identity(claims)
    return cancel_friend_request(user_uuid=user_uuid, email=email, target_user_id=user_id)


def build_remove_friend_response(claims: dict[str, Any], user_id: int) -> bool:
    user_uuid, email = _required_identity(claims)
    return remove_friend(user_uuid=user_uuid, email=email, friend_user_id=user_id)


def build_user_profile_response(claims: dict[str, Any]) -> dict[str, Any]:
    user_uuid = claims.get("sub")
    email = claims.get("email")
    if not user_uuid or not email:
        raise RuntimeError("Authenticated user identity is missing sub or email.")

    profile = get_or_create_user_profile(
        user_uuid=str(user_uuid),
        email=str(email),
        first_name=_optional_claim(claims, "given_name"),
        last_name=_optional_claim(claims, "family_name"),
    )
    return _with_profile_photo(profile)


def build_create_profile_photo_upload_response(
    claims: dict[str, Any], content_type: str
) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    if not isinstance(content_type, str):
        raise RuntimeError("Profile photo content type is required.")
    profile = get_or_create_user_profile(user_uuid=user_uuid, email=email)
    return create_profile_photo_upload(profile["id"], content_type)


def _with_profile_photo(profile: dict[str, Any]) -> dict[str, Any]:
    url = profile_photo_url(profile["id"])
    return profile if url is None else {**profile, "profilePhotoUrl": url}


def _with_friend_profile_photo(relationship: dict[str, Any]) -> dict[str, Any]:
    return {**relationship, "user": _with_profile_photo(relationship["user"])}


def build_add_like_response(claims: dict[str, Any], movie_id: int) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    movie_id = _required_movie_id(movie_id)

    return add_movie_like(
        user_uuid=user_uuid,
        email=email,
        movie_id=movie_id,
    )


def build_remove_like_response(claims: dict[str, Any], movie_id: int) -> bool:
    user_uuid, email = _required_identity(claims)
    movie_id = _required_movie_id(movie_id)

    return remove_movie_like(
        user_uuid=user_uuid,
        email=email,
        movie_id=movie_id,
    )


def build_watchlist_response(
    claims: dict[str, Any],
    status: str | None,
) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    items = get_watchlist(user_uuid=user_uuid, email=email, status=status)
    return enrich_movies(items)


def build_shared_watchlist_response(
    claims: dict[str, Any],
    friend_user_id: int,
) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    items = get_shared_watchlist(
        user_uuid=user_uuid,
        email=email,
        friend_user_id=friend_user_id,
    )
    return enrich_movies(items)


def build_watchlist_entries_response(claims: dict[str, Any]) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    return get_watchlist_entries(user_uuid=user_uuid, email=email)


def build_movie_list_page(
    claims: dict[str, Any],
    before: Any,
    status: str | None = None,
) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    page = get_movie_list_page(user_uuid=user_uuid, email=email, before=before, status=status)
    return {**page, "items": enrich_movies(page["items"])}


def build_likes_response(
    claims: dict[str, Any], *, include_movie: bool = True,
) -> list[dict[str, Any]]:
    user_uuid, email = _required_identity(claims)
    likes = get_movie_likes(user_uuid=user_uuid, email=email)
    return enrich_movies(likes) if include_movie else likes


def build_add_to_watchlist_response(
    claims: dict[str, Any],
    movie_id: int,
) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    movie_id = _required_movie_id(movie_id)
    return add_to_watchlist(user_uuid=user_uuid, email=email, movie_id=movie_id)


def build_mark_watched_response(
    claims: dict[str, Any],
    movie_id: int,
) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    movie_id = _required_movie_id(movie_id)
    return mark_movie_watched(user_uuid=user_uuid, email=email, movie_id=movie_id)


def build_remove_from_watchlist_response(
    claims: dict[str, Any],
    movie_id: int,
) -> bool:
    user_uuid, email = _required_identity(claims)
    movie_id = _required_movie_id(movie_id)
    return remove_from_watchlist(user_uuid=user_uuid, email=email, movie_id=movie_id)


def _required_identity(claims: dict[str, Any]) -> tuple[str, str]:
    user_uuid = claims.get("sub")
    email = claims.get("email")
    if not user_uuid or not email:
        raise RuntimeError("Authenticated user identity is missing sub or email.")
    return str(user_uuid), str(email)


def _required_movie_id(movie_id: int) -> int:
    if not isinstance(movie_id, int):
        raise RuntimeError("Movie ID is required.")
    return movie_id


def build_update_user_response(
    claims: dict[str, Any],
    input: dict[str, Any],
) -> dict[str, Any]:
    user_uuid = claims.get("sub")
    email = claims.get("email")
    username = input.get("username")
    if not user_uuid or not email:
        raise RuntimeError("Authenticated user identity is missing sub or email.")
    if not isinstance(username, str) or not username.strip():
        raise RuntimeError("Username is required.")

    profile = update_user_profile(
        user_uuid=str(user_uuid),
        email=str(email),
        username=username.strip(),
        first_name=_optional_input(input, "firstName"),
        last_name=_optional_input(input, "lastName"),
    )
    return _with_profile_photo(profile)


def _optional_input(input: dict[str, Any], key: str) -> str | None:
    value = input.get(key)
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _identity_claims(context: dict[str, Any]) -> dict[str, Any]:
    event = context.get("event") or {}
    identity = event.get("identity") or {}
    claims = identity.get("claims")
    if isinstance(claims, dict):
        return claims

    request_context = event.get("requestContext") or {}
    authorizer = request_context.get("authorizer") or {}
    claims = authorizer.get("claims")
    return claims if isinstance(claims, dict) else {}


def _optional_claim(claims: dict[str, Any], key: str) -> str | None:
    value = claims.get(key)
    return str(value) if value else None


def build_movie_comments_response(
    claims: dict[str, Any],
    movie_id: int,
    before: Any = None,
) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    return list_comments(
        user_uuid=user_uuid, email=email, movie_id=movie_id, before=before,
    )


def build_add_movie_comment_response(
    claims: dict[str, Any],
    movie_id: int,
    body: str,
) -> dict[str, Any]:
    user_uuid, email = _required_identity(claims)
    return add_comment(
        user_uuid=user_uuid, email=email, movie_id=movie_id, body=body,
    )


def build_delete_movie_comment_response(
    claims: dict[str, Any],
    comment_id: int,
) -> bool:
    user_uuid, email = _required_identity(claims)
    return delete_comment(
        user_uuid=user_uuid, email=email, comment_id=comment_id,
    )


def resolve_movie_comments(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
    before: Any = None,
) -> dict[str, Any]:
    return build_movie_comments_response(
        _identity_claims(info.context or {}), movieId, before,
    )


def resolve_add_movie_comment(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
    body: str,
) -> dict[str, Any]:
    return build_add_movie_comment_response(
        _identity_claims(info.context or {}), movieId, body,
    )


def resolve_delete_movie_comment(
    _source: Any,
    info: GraphQLResolveInfo,
    commentId: int,
) -> bool:
    return build_delete_movie_comment_response(
        _identity_claims(info.context or {}), commentId,
    )


def build_movie_response(
    claims: dict[str, Any],
    movie_id: int,
) -> dict[str, Any] | None:
    user_uuid, email = _required_identity(claims)
    if type(movie_id) is not int or movie_id <= 0:
        raise RuntimeError("A positive movie ID is required.")

    movie = enrich_movies([{"movieId": movie_id}])[0]["movie"]
    if movie is None:
        return None

    state = get_movie_user_state(
        user_uuid=user_uuid, email=email, movie_id=movie_id,
    )
    return {"movie": movie, **state}


def resolve_movie(
    _source: Any,
    info: GraphQLResolveInfo,
    movieId: int,
) -> dict[str, Any] | None:
    return build_movie_response(
        _identity_claims(info.context or {}), movieId,
    )


schema = build_schema(SCHEMA_PATH.read_text(encoding="utf-8"))
query_type = schema.get_type("Query")
users_type = schema.get_type("Users")
movies_type = schema.get_type("Movies")
mutation_type = schema.get_type("Mutation")

if query_type is None:
    raise RuntimeError("Schema is missing Query type.")
if users_type is None:
    raise RuntimeError("Schema is missing Users type.")
if movies_type is None:
    raise RuntimeError("Schema is missing Movies type.")
if mutation_type is None:
    raise RuntimeError("Schema is missing Mutation type.")

query_type.fields["health"].resolve = resolve_health
query_type.fields["users"].resolve = resolve_users
query_type.fields["movies"].resolve = resolve_movies
users_type.fields["profile"].resolve = resolve_profile
users_type.fields["findUsers"].resolve = resolve_user_search
users_type.fields["friends"].resolve = resolve_friends
users_type.fields["incomingFriendRequests"].resolve = resolve_incoming_friend_requests
users_type.fields["outgoingFriendRequests"].resolve = resolve_outgoing_friend_requests
users_type.fields["watchlist"].resolve = resolve_watchlist
users_type.fields["sharedWatchlist"].resolve = resolve_shared_watchlist
users_type.fields["watchlistEntries"].resolve = resolve_watchlist_entries
users_type.fields["likes"].resolve = resolve_likes
users_type.fields["likesPage"].resolve = resolve_likes_page
users_type.fields["watchlistPage"].resolve = resolve_watchlist_page
movies_type.fields["search"].resolve = resolve_movie_search
movies_type.fields["byGenre"].resolve = resolve_movies_by_genre
movies_type.fields["people"].resolve = resolve_movie_people
mutation_type.fields["updateUser"].resolve = resolve_update_user
mutation_type.fields["createProfilePhotoUpload"].resolve = (
    resolve_create_profile_photo_upload
)
query_type.fields["movieNightInvitations"].resolve = resolve_movie_night_invitations
mutation_type.fields["respondToMovieNight"].resolve = resolve_respond_to_movie_night
mutation_type.fields["sendMovieInvitation"].resolve = (
    resolve_send_movie_invitation
)
mutation_type.fields["addLike"].resolve = resolve_add_like
mutation_type.fields["removeLike"].resolve = resolve_remove_like
mutation_type.fields["addToWatchlist"].resolve = resolve_add_to_watchlist
mutation_type.fields["markWatched"].resolve = resolve_mark_watched
mutation_type.fields["removeFromWatchlist"].resolve = resolve_remove_from_watchlist
mutation_type.fields["sendFriendRequest"].resolve = lambda _source, info, userId: build_send_friend_request_response(_identity_claims(info.context or {}), userId)
mutation_type.fields["acceptFriendRequest"].resolve = lambda _source, info, userId: build_accept_friend_request_response(_identity_claims(info.context or {}), userId)
mutation_type.fields["declineFriendRequest"].resolve = lambda _source, info, userId: build_decline_friend_request_response(_identity_claims(info.context or {}), userId)
mutation_type.fields["cancelFriendRequest"].resolve = lambda _source, info, userId: build_cancel_friend_request_response(_identity_claims(info.context or {}), userId)
mutation_type.fields["removeFriend"].resolve = lambda _source, info, userId: build_remove_friend_response(_identity_claims(info.context or {}), userId)

query_type.fields["movieComments"].resolve = resolve_movie_comments
mutation_type.fields["addMovieComment"].resolve = resolve_add_movie_comment
mutation_type.fields["deleteMovieComment"].resolve = resolve_delete_movie_comment

query_type.fields["movie"].resolve = resolve_movie
