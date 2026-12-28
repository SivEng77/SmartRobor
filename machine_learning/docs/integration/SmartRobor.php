<?php
namespace App\Services;

use Illuminate\Support\Facades\Http;
use Illuminate\Http\Client\ConnectionException;
use RuntimeException;

final readonly class ScreeningRequest {
    public function __construct(public string $province, public float $latitude,
        public float $longitude, public string $investment_budget,
        public string $max_monthly_rent, public float $available_space,
        public string $emergency_reserve, public string $currency) {}
}
final readonly class ScreeningResponse {
    public function __construct(public string $status, public array $recommendations,
        public string $requestId, public array $snapshot) {}
}
final class SmartRobor {
    public function recommend(ScreeningRequest $request): ScreeningResponse {
        try {
            $response = Http::acceptJson()->withToken(config('services.smartrobor.token'))
                ->connectTimeout(2)->timeout(6)
                ->post(config('services.smartrobor.url').'/api/v2/recommend', (array) $request);
        } catch (ConnectionException $e) {
            throw new RuntimeException('Screening unavailable', 503, $e);
        }
        if ($response->status() === 422) {
            throw new \InvalidArgumentException('Check location, category and budget');
        }
        $response->throw();
        $data = $response->json();
        return new ScreeningResponse($data['status'], $data['recommendations'],
            $response->header('X-Request-ID'), $data);
    }
}