# C2 — Docker + Chroma server

> Brief 2 tầng. Đọc OVERVIEW trước; IMPLEMENTATION khi sắp BUILD.
> Chỗ trên map: lớp **Serve** — api + vector DB tách process.
> Trước: [`../C1/brief.md`](../C1/brief.md). Sau: [`../C3/brief.md`](../C3/brief.md).
> Compose: api / chroma / redis / postgres. Migrate persist-dir → server.

| File | Việc |
|---|---|
| [`OVERVIEW.md`](OVERVIEW.md) | Vì sao tách Chroma server; networking compose; demo vs prod |
| [`IMPLEMENTATION.md`](IMPLEMENTATION.md) | docker-compose; đổi client store → HttpClient; PROVE |

Postgres/redis trong compose **có mặt**; schema HIS seed = C5; semantic cache logic đã có nền — C2 lo hạ tầng chạy chung.
