create index concurrently if not exists movie_likes_user_created_movie_idx
  on movie_likes (user_id, created_at desc, movie_id desc);

create index concurrently if not exists movie_watchlist_user_status_added_movie_idx
  on movie_watchlist (user_id, status, added_at desc, movie_id desc);
