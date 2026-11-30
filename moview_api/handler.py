from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from typing import Any

from graphql import graphql_sync

from moview_api.movie_night import list_movie_nights, respond_to_movie_night
from moview_api.auth import cognito
from moview_api.movie_details import movie_details_budget
from moview_api.tmdb import discover_movies_by_genre, search_movies, search_people
from moview_api.schema import (
    build_movie_response,
    build_movie_comments_response,
    build_add_movie_comment_response,
    build_delete_movie_comment_response,
    build_accept_friend_request_response,
    build_add_like_response,
    build_cancel_friend_request_response,
    build_create_profile_photo_upload_response,
    build_decline_friend_request_response,
    build_friends_response,
    build_incoming_friend_requests_response,
    build_outgoing_friend_requests_response,
    build_remove_friend_response,
    build_send_friend_request_response,
    build_shared_watchlist_response,
    build_user_search_response,
    build_add_to_watchlist_response,
    build_likes_response,
    build_movie_list_page,
    build_mark_watched_response,
    build_remove_like_response,
    build_remove_from_watchlist_response,
    build_send_movie_invitation_response,
    movie_night_user_id,
    build_update_user_response,
    build_user_profile_response,
    build_watchlist_entries_response,
    build_watchlist_response,
    schema,
)


JsonObject = dict[str, Any]


def lambda_handler(event: JsonObject, context: Any) -> JsonObject:
    """AWS Lambda entry point for HTTP GraphQL, AppSync, and Cognito events."""
    with movie_details_budget(context):
        if cognito.is_post_confirmation_event(event):
            return cognito.handle_post_confirmation(event)

        if _is_appsync_resolver_event(event):
            return _handle_appsync_resolver(event, context)

        return _handle_http_graphql(event, context)


def _handle_http_graphql(event: JsonObject, context: Any) -> JsonObject:
    method = _http_method(event)
    if method == "GET":
        params = event.get("queryStringParameters") or {}
        query = params.get("query")
        variables = _json_or_none(params.get("variables"))
        operation_name = params.get("operationName")
    else:
        payload = _json_body(event)
        query = payload.get("query")
        variables = payload.get("variables")
        operation_name = payload.get("operationName")

    if not query:
        return _http_response(400, {"errors": [{"message": "Missing GraphQL query."}]})

    result = graphql_sync(
        schema,
        query,
        variable_values=variables,
        operation_name=operation_name,
        context_value={"event": event, "lambda_context": context},
    )

    body: JsonObject = {}
    if result.errors:
        body["errors"] = [_format_graphql_error(error) for error in result.errors]
    if result.data is not None:
        body["data"] = result.data

    return _http_response(200 if not result.errors else 400, body)


def _handle_appsync_resolver(event: JsonObject, context: Any) -> JsonObject:
    field_name = _appsync_field_name(event)
    arguments = event.get("arguments") or {}

    if field_name == "health":
        return {"ok": True, "service": "moview-api"}

    if field_name == "users":
        return {}

    if field_name == "movies":
        return {}

    if field_name == "search":
        return search_movies(arguments.get("query") or "")

    if field_name == "byGenre":
        return discover_movies_by_genre(
            arguments.get("genreId"), arguments.get("page", 1),
            arguments.get("includeAdult", False), arguments.get("personId"),
            arguments.get("certification"),
        )

    if field_name == "people":
        return search_people(
            arguments.get("query") or "", arguments.get("includeAdult", False)
        )

    if field_name == "findUsers":
        return build_user_search_response(_appsync_claims(event), arguments.get("query") or "")

    if field_name == "friends":
        return build_friends_response(_appsync_claims(event))

    if field_name == "incomingFriendRequests":
        return build_incoming_friend_requests_response(_appsync_claims(event))

    if field_name == "outgoingFriendRequests":
        return build_outgoing_friend_requests_response(_appsync_claims(event))

    if field_name == "sendFriendRequest":
        return build_send_friend_request_response(_appsync_claims(event), arguments.get("userId"))

    if field_name == "acceptFriendRequest":
        return build_accept_friend_request_response(_appsync_claims(event), arguments.get("userId"))

    if field_name == "declineFriendRequest":
        return build_decline_friend_request_response(_appsync_claims(event), arguments.get("userId"))

    if field_name == "cancelFriendRequest":
        return build_cancel_friend_request_response(_appsync_claims(event), arguments.get("userId"))

    if field_name == "removeFriend":
        return build_remove_friend_response(_appsync_claims(event), arguments.get("userId"))

    if field_name == "profile":
        return build_user_profile_response(_appsync_claims(event))

    if field_name == "watchlist":
        return build_watchlist_response(_appsync_claims(event), arguments.get("status"))

    if field_name == "sharedWatchlist":
        return build_shared_watchlist_response(
            _appsync_claims(event),
            arguments.get("friendUserId"),
        )

    if field_name == "watchlistEntries":
        return build_watchlist_entries_response(_appsync_claims(event))

    if field_name == "likesPage":
        return build_movie_list_page(_appsync_claims(event), arguments.get("before"))

    if field_name == "watchlistPage":
        return build_movie_list_page(
            _appsync_claims(event), arguments.get("before"), arguments["status"],
        )

    if field_name == "likes":
        claims = _appsync_claims(event)
        if arguments.get("includeMovie") is False:
            return build_likes_response(claims, include_movie=False)
        return build_likes_response(claims)

    if field_name == "updateUser":
        return build_update_user_response(
            _appsync_claims(event), arguments.get("input") or {}
        )

    if field_name == "createProfilePhotoUpload":
        return build_create_profile_photo_upload_response(
            _appsync_claims(event), arguments.get("contentType")
        )

    if field_name == "movieNightInvitations":
        return list_movie_nights(movie_night_user_id(_appsync_claims(event)))

    if field_name == "respondToMovieNight":
        return respond_to_movie_night(
            movie_night_user_id(_appsync_claims(event)),
            arguments.get("id"),
            arguments.get("decision"),
        )

    if field_name == "sendMovieInvitation":
        return build_send_movie_invitation_response(
            _appsync_claims(event),
            arguments.get("input") or {},
        )

    if field_name == "addLike":
        return build_add_like_response(_appsync_claims(event), arguments.get("movieId"))

    if field_name == "removeLike":
        return build_remove_like_response(_appsync_claims(event), arguments.get("movieId"))

    if field_name == "addToWatchlist":
        return build_add_to_watchlist_response(
            _appsync_claims(event), arguments.get("movieId")
        )

    if field_name == "markWatched":
        return build_mark_watched_response(_appsync_claims(event), arguments.get("movieId"))

    if field_name == "removeFromWatchlist":
        return build_remove_from_watchlist_response(
            _appsync_claims(event), arguments.get("movieId")
        )

    if field_name == "movieComments":
        return build_movie_comments_response(
            _appsync_claims(event),
            arguments.get("movieId"),
            arguments.get("before"),
        )

    if field_name == "addMovieComment":
        return build_add_movie_comment_response(
            _appsync_claims(event),
            arguments.get("movieId"),
            arguments.get("body"),
        )

    if field_name == "deleteMovieComment":
        return build_delete_movie_comment_response(
            _appsync_claims(event),
            arguments.get("commentId"),
        )

    if field_name == "movie":
        return build_movie_response(
            _appsync_claims(event),
            arguments.get("movieId"),
        )

    raise ValueError(f"Unsupported AppSync field: {field_name}")


def _is_appsync_resolver_event(event: JsonObject) -> bool:
    return _appsync_field_name(event) is not None


def _appsync_field_name(event: JsonObject) -> str | None:
    info = event.get("info") or {}
    return event.get("fieldName") or info.get("fieldName")


def _appsync_claims(event: JsonObject) -> dict[str, Any]:
    identity = event.get("identity") or {}
    claims = identity.get("claims")
    return claims if isinstance(claims, dict) else {}


def _http_method(event: JsonObject) -> str:
    request_context = event.get("requestContext") or {}
    http_context = request_context.get("http") or {}
    return (
        http_context.get("method")
        or request_context.get("httpMethod")
        or event.get("httpMethod")
        or "POST"
    ).upper()


def _json_body(event: JsonObject) -> JsonObject:
    body = event.get("body")
    if body is None:
        return event if "query" in event else {}

    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")

    if isinstance(body, dict):
        return body

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        return {}

    return parsed if isinstance(parsed, dict) else {}


def _json_or_none(value: str | None) -> Any:
    if not value:
        return None

    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return None


def _http_response(status_code: int, body: JsonObject) -> JsonObject:
    return {
        "statusCode": status_code,
        "headers": {
            "content-type": "application/json",
            "access-control-allow-origin": "*",
        },
        "body": json.dumps(body),
    }


def _format_graphql_error(error: Any) -> JsonObject:
    formatted: JsonObject = {"message": error.message}
    if error.locations:
        formatted["locations"] = [
            {"line": location.line, "column": location.column}
            for location in error.locations
        ]
    if error.path:
        formatted["path"] = error.path
    return formatted


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m moview_api.handler <event.json>")

    event = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    response = lambda_handler(event, context=None)
    print(json.dumps(response, indent=2))


if __name__ == "__main__":
    main()
