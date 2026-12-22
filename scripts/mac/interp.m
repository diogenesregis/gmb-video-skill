// Camera lenta com quadros intermediarios gerados pelo VTFrameProcessor (Frame Rate Conversion, ML da Apple).
// uso: interp entrada.mov saida.mov fator   (fator = quadros de saida por quadro de entrada; 2.0 = 50% de velocidade)
#import <Foundation/Foundation.h>
#import <AVFoundation/AVFoundation.h>
#import <VideoToolbox/VideoToolbox.h>
#import <CoreVideo/CoreVideo.h>

static CVPixelBufferRef novoBuffer(CVPixelBufferPoolRef pool) {
    CVPixelBufferRef pb = NULL;
    if (CVPixelBufferPoolCreatePixelBuffer(kCFAllocatorDefault, pool, &pb) != kCVReturnSuccess) return NULL;
    return pb;
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc < 4) { fprintf(stderr, "uso: interp entrada.mov saida.mov fator\n"); return 1; }
        NSURL *inURL = [NSURL fileURLWithPath:@(argv[1])];
        NSURL *outURL = [NSURL fileURLWithPath:@(argv[2])];
        double fator = atof(argv[3]);
        if (!VTFrameRateConversionConfiguration.isSupported) { fprintf(stderr, "Frame rate conversion nao suportado\n"); return 2; }
        AVURLAsset *asset = [AVURLAsset URLAssetWithURL:inURL options:nil];
        AVAssetTrack *track = [[asset tracksWithMediaType:AVMediaTypeVideo] firstObject];
        if (!track) { fprintf(stderr, "sem trilha de video\n"); return 3; }
        CGSize size = track.naturalSize;
        float fps = track.nominalFrameRate;
        CMTime fdur = track.minFrameDuration;
        NSInteger W = (NSInteger)size.width, H = (NSInteger)size.height;
        VTFrameRateConversionConfiguration *cfg = [[VTFrameRateConversionConfiguration alloc]
            initWithFrameWidth:W frameHeight:H usePrecomputedFlow:NO
            qualityPrioritization:VTFrameRateConversionConfigurationQualityPrioritizationQuality
            revision:VTFrameRateConversionConfiguration.defaultRevision];
        if (!cfg) { fprintf(stderr, "configuracao recusada para %ldx%ld\n", (long)W, (long)H); return 4; }
        fprintf(stderr, "entrada %ldx%ld %.3f qps | formatos aceitos: %s\n", (long)W, (long)H, fps, [[cfg.frameSupportedPixelFormats description] UTF8String]);
        VTFrameProcessor *proc = [[VTFrameProcessor alloc] init];
        NSError *err = nil;
        if (![proc startSessionWithConfiguration:cfg error:&err]) { fprintf(stderr, "sessao: %s\n", [[err description] UTF8String]); return 5; }

        NSMutableDictionary *srcA = [cfg.sourcePixelBufferAttributes mutableCopy];
        srcA[(id)kCVPixelBufferWidthKey] = @(W); srcA[(id)kCVPixelBufferHeightKey] = @(H);
        NSMutableDictionary *dstA = [cfg.destinationPixelBufferAttributes mutableCopy];
        dstA[(id)kCVPixelBufferWidthKey] = @(W); dstA[(id)kCVPixelBufferHeightKey] = @(H);
        CVPixelBufferPoolRef srcPool = NULL, dstPool = NULL;
        CVPixelBufferPoolCreate(kCFAllocatorDefault, NULL, (__bridge CFDictionaryRef)srcA, &srcPool);
        CVPixelBufferPoolCreate(kCFAllocatorDefault, NULL, (__bridge CFDictionaryRef)dstA, &dstPool);
        id fmtObj = srcA[(id)kCVPixelBufferPixelFormatTypeKey];
        NSNumber *fmt = [fmtObj isKindOfClass:[NSArray class]] ? [fmtObj firstObject] : fmtObj;
        fprintf(stderr, "formato de leitura: %u\n", fmt.unsignedIntValue);

        AVAssetReader *reader = [AVAssetReader assetReaderWithAsset:asset error:&err];
        AVAssetReaderTrackOutput *rout = [AVAssetReaderTrackOutput assetReaderTrackOutputWithTrack:track
            outputSettings:@{(id)kCVPixelBufferPixelFormatTypeKey: fmt, (id)kCVPixelBufferIOSurfacePropertiesKey: @{}}];
        rout.alwaysCopiesSampleData = NO;
        [reader addOutput:rout];
        [reader startReading];

        [[NSFileManager defaultManager] removeItemAtURL:outURL error:nil];
        AVAssetWriter *writer = [AVAssetWriter assetWriterWithURL:outURL fileType:AVFileTypeQuickTimeMovie error:&err];
        NSDictionary *vs = @{AVVideoCodecKey: AVVideoCodecTypeAppleProRes422HQ, AVVideoWidthKey: @(W), AVVideoHeightKey: @(H),
                             AVVideoColorPropertiesKey: @{AVVideoColorPrimariesKey: AVVideoColorPrimaries_ITU_R_709_2,
                                                          AVVideoTransferFunctionKey: AVVideoTransferFunction_ITU_R_709_2,
                                                          AVVideoYCbCrMatrixKey: AVVideoYCbCrMatrix_ITU_R_709_2}};
        AVAssetWriterInput *win = [AVAssetWriterInput assetWriterInputWithMediaType:AVMediaTypeVideo outputSettings:vs];
        win.expectsMediaDataInRealTime = NO;
        AVAssetWriterInputPixelBufferAdaptor *ad = [AVAssetWriterInputPixelBufferAdaptor assetWriterInputPixelBufferAdaptorWithAssetWriterInput:win sourcePixelBufferAttributes:nil];
        [writer addInput:win];
        [writer startWriting];
        [writer startSessionAtSourceTime:kCMTimeZero];

        VTPixelTransferSessionRef xfer = NULL;
        VTPixelTransferSessionCreate(kCFAllocatorDefault, &xfer);

        // le todos os quadros de entrada (clipes curtos) para buffers do pool de origem
        NSMutableArray *frames = [NSMutableArray array];
        CMSampleBufferRef sb;
        while ((sb = [rout copyNextSampleBuffer])) {
            CVPixelBufferRef ib = CMSampleBufferGetImageBuffer(sb);
            CVPixelBufferRef pb = novoBuffer(srcPool);
            VTPixelTransferSessionTransferImage(xfer, ib, pb);
            [frames addObject:(__bridge_transfer id)pb];
            CFRelease(sb);
        }
        NSInteger n = frames.count;
        fprintf(stderr, "quadros lidos: %ld\n", (long)n);
        NSInteger nout = (NSInteger)floor((n - 1) * fator + 1e-6) + 1;
        int32_t ts = 30000; CMTime passo = CMTimeMake(1001, ts);
        (void)fdur;  // saida sempre em 29,97 qps
        NSInteger escritos = 0;
        for (NSInteger k = 0; k < nout; k++) {
            double p = k / fator;
            NSInteger i = (NSInteger)floor(p + 1e-9);
            double fase = p - i;
            CVPixelBufferRef saida = NULL;
            if (fase < 1e-6 || i + 1 >= n) {
                saida = (__bridge CVPixelBufferRef)frames[MIN(i, n - 1)];
                CVPixelBufferRetain(saida);
            } else {
                CVPixelBufferRef a = (__bridge CVPixelBufferRef)frames[i];
                CVPixelBufferRef b = (__bridge CVPixelBufferRef)frames[i + 1];
                CMTime ta = CMTimeMultiply(CMTimeMake(1001, 30000), (int32_t)i);
                CMTime tb = CMTimeMultiply(CMTimeMake(1001, 30000), (int32_t)(i + 1));
                CMTime tm = CMTimeMakeWithSeconds(CMTimeGetSeconds(ta) + fase * CMTimeGetSeconds(CMTimeSubtract(tb, ta)), 600000);
                VTFrameProcessorFrame *fa = [[VTFrameProcessorFrame alloc] initWithBuffer:a presentationTimeStamp:ta];
                VTFrameProcessorFrame *fb = [[VTFrameProcessorFrame alloc] initWithBuffer:b presentationTimeStamp:tb];
                CVPixelBufferRef d = novoBuffer(dstPool);
                VTFrameProcessorFrame *fd = [[VTFrameProcessorFrame alloc] initWithBuffer:d presentationTimeStamp:tm];
                VTFrameRateConversionParameters *par = [[VTFrameRateConversionParameters alloc] initWithSourceFrame:fa nextFrame:fb opticalFlow:nil
                    interpolationPhase:@[@((float)fase)] submissionMode:VTFrameRateConversionParametersSubmissionModeRandom destinationFrames:@[fd]];
                if (!par || ![proc processWithParameters:par error:&err]) {
                    fprintf(stderr, "falha na interpolacao do quadro %ld: %s\n", (long)k, [[err description] UTF8String]);
                    CVPixelBufferRelease(d); return 6;
                }
                saida = d;
            }
            while (!win.readyForMoreMediaData) [NSThread sleepForTimeInterval:0.002];
            if (![ad appendPixelBuffer:saida withPresentationTime:CMTimeMultiply(passo, (int32_t)k)]) {
                fprintf(stderr, "falha ao gravar quadro %ld: %s\n", (long)k, [[writer.error description] UTF8String]); return 7;
            }
            CVPixelBufferRelease(saida);
            escritos++;
        }
        [win markAsFinished];
        dispatch_semaphore_t sem = dispatch_semaphore_create(0);
        [writer finishWritingWithCompletionHandler:^{ dispatch_semaphore_signal(sem); }];
        dispatch_semaphore_wait(sem, DISPATCH_TIME_FOREVER);
        [proc endSession];
        fprintf(stderr, "ok: %ld quadros de saida (status %ld)\n", (long)escritos, (long)writer.status);
    }
    return 0;
}
