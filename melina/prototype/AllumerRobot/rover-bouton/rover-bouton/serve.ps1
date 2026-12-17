$ErrorActionPreference = 'Stop'
$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 8765)
$listener.Start()
$pagePath = Join-Path $PSScriptRoot 'index.html'

while ($true) {
    $client = $listener.AcceptTcpClient()
    try {
        $stream = $client.GetStream()
        $buffer = New-Object byte[] 2048
        $request = ''
        while ($request -notmatch "`r`n`r`n") {
            $count = $stream.Read($buffer, 0, $buffer.Length)
            if ($count -le 0) { break }
            $request += [System.Text.Encoding]::ASCII.GetString($buffer, 0, $count)
            if ($request.Length -gt 16384) { break }
        }

        $firstLine = ($request -split "`r`n")[0]
        if ($firstLine -match '^GET (/|/index\.html)(\?|\s)') {
            $pageBytes = [System.IO.File]::ReadAllBytes($pagePath)
            $header = "HTTP/1.1 200 OK`r`nContent-Type: text/html; charset=utf-8`r`nContent-Length: $($pageBytes.Length)`r`nCache-Control: no-store`r`nConnection: close`r`n`r`n"
            $headerBytes = [System.Text.Encoding]::ASCII.GetBytes($header)
            $stream.Write($headerBytes, 0, $headerBytes.Length)
            $stream.Write($pageBytes, 0, $pageBytes.Length)
        } else {
            $body = [System.Text.Encoding]::UTF8.GetBytes('Not found')
            $header = "HTTP/1.1 404 Not Found`r`nContent-Type: text/plain; charset=utf-8`r`nContent-Length: $($body.Length)`r`nConnection: close`r`n`r`n"
            $headerBytes = [System.Text.Encoding]::ASCII.GetBytes($header)
            $stream.Write($headerBytes, 0, $headerBytes.Length)
            $stream.Write($body, 0, $body.Length)
        }
        $stream.Flush()
    } catch {
        # Ignore a client that closes its local connection early.
    } finally {
        $client.Close()
    }
}
