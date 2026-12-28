# Flutter client
Use the authenticated Spring endpoint. Store only the user's short-lived credential in secure storage. Each conversation has a server-issued ID. Clear the message buffer on switch and cancel any active subscription. Example using Dio with dart:convert follows.

```dart
class Reply {
  final String answer;
  final List<dynamic> missing;
  Reply.fromJson(Map<String,dynamic> x)
    : answer=x['answer'] as String, missing=x['missing'] ?? [];
}
final dio = Dio(BaseOptions(baseUrl: backendUrl,
  connectTimeout: const Duration(seconds: 8),
  receiveTimeout: const Duration(seconds: 130),
  headers: {'Authorization': 'Bearer $userToken'}));
final cancel = CancelToken();
final response = await dio.post<ResponseBody>('/conversations/$id/stream',
    data: {'message': message, 'language': 'km'}, cancelToken: cancel,
    options: Options(responseType: ResponseType.stream));
var event = '';
await for (final line in response.data!.stream.cast<List<int>>()
    .transform(utf8.decoder).transform(const LineSplitter())) {
  if (line.startsWith('event: ')) event = line.substring(7);
  if (!line.startsWith('data: ')) continue;
  final value = jsonDecode(line.substring(6));
  if (event == 'delta') appendText(value as String);
  if (event == 'result') replaceReply(Reply.fromJson(value));
  if (event == 'error') showError(value['detail']);
}
```

The example assumes a single JSON data line per event and a Spring relay preserving that format. Use cancel.cancel() on stop. Decode UTF-8 across packet boundaries to preserve Khmer. Handle DioException by status, retain the draft after a timeout, and discard an incomplete answer if no result arrives. Never insert model text as executable HTML. The mobile and Java snippets are integration guidance and were not compiled against your apps.