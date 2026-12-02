# FP32 NCHW inference, with the parameter descriptor prepared by PyTorch.
IDS['cudnnBatchNormalizationForwardInference'] = 0x333c
add('cudnnBatchNormalizationForwardInference', D,
    '''cudnnHandle_t handle, cudnnBatchNormMode_t mode,
    const void *alpha, const void *beta,
    const cudnnTensorDescriptor_t xd, const void *x,
    const cudnnTensorDescriptor_t yd, void *y,
    const cudnnTensorDescriptor_t params, const void *scale, const void *bias,
    const void *mean, const void *variance, double epsilon''',
    '''if (!alpha || !beta || !x || !y || !scale || !bias || !mean || !variance) BAD;
    if (mode != CUDNN_BATCHNORM_SPATIAL) UNSUP;
    PUT(0,handle); PUT(1,mode); PUT(2,xd); PUT(3,yd); PUT(4,params);
    memcpy(p+40,alpha,sizeof(float)); memcpy(p+48,beta,sizeof(float));
    memcpy(p+56,&epsilon,sizeof(epsilon));
    REF(8,x,1); REF(10,y,1); REF(12,scale,1); REF(14,bias,1);
    REF(16,mean,1); REF(18,variance,1);''',
    '''
    DNN(0,handle); OBJ(2,TENSOR,xd); OBJ(3,TENSOR,yd); OBJ(4,TENSOR,params);
    if (A(1) != CUDNN_BATCHNORM_SPATIAL) UNSUP;
    int xdims[4], ydims[4], pdims[4];
    size_t xbytes = packed_bn_bytes(xd,xdims);
    size_t ybytes = packed_bn_bytes(yd,ydims);
    size_t pbytes = packed_bn_bytes(params,pdims);
    if (!xbytes || !ybytes || !pbytes) UNSUP;
    if (memcmp(xdims,ydims,sizeof(xdims)) || pdims[0]!=1 ||
        pdims[1]!=xdims[1] || pdims[2]!=1 || pdims[3]!=1) BAD;
    float alpha,beta;
    double epsilon;
    memcpy(&alpha,p+40,sizeof(alpha)); memcpy(&beta,p+48,sizeof(beta));
    memcpy(&epsilon,p+56,sizeof(epsilon));
    if (!isfinite(epsilon) || epsilon < CUDNN_BN_MIN_EPSILON) BAD;
    DEV(8,xbytes,0,x); DEV(10,ybytes,0,y);
    DEV(12,pbytes,0,scale); DEV(14,pbytes,0,bias);
    DEV(16,pbytes,0,mean); DEV(18,pbytes,0,variance);
    rc = cudnnBatchNormalizationForwardInference(handle,CUDNN_BATCHNORM_SPATIAL,
        &alpha,&beta,xd,x,yd,y,params,scale,bias,mean,variance,epsilon);''')
